use std::ops::Add;

use rustc_hash::{FxHashSet as HashSet};

use crate::backend::mir::{mir_context::MirContext, mir_inst::{MirInst, MirInstKind}};

// 依赖关系
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum DependenceKind {
    Flow,    // 写后读
    Reverse,    // 读后写
    Output,    // 写后写
    Memory,    // 内存相关
    Control,   // 控制相关
}

// 获取依赖关系
pub fn get_depend(ctx: &MirContext, i1: MirInst, i2: MirInst) -> HashSet<DependenceKind> {
    let mut result = HashSet::default();
    let def_i1 = if i1.is_call(ctx) {
        if i1.is_void(ctx) {
            vec![]
        } else {
            vec![i1.get_ret_reg(ctx)]
        }
    } else {
        i1.def(ctx)
    };
    let def_i2 = if i2.is_call(ctx) {
        if i2.is_void(ctx) {
            vec![]
        } else {
            vec![i2.get_ret_reg(ctx)]
        }
    } else {
        i2.def(ctx)
    };
    // 流依赖
    for reg1 in def_i1.iter() {
        for reg2 in i2.uses(ctx) {
            if *reg1 == reg2 {
                result.insert(DependenceKind::Flow);
            }
        }
    }
    // 反向依赖
    for reg1 in i1.uses(ctx) {
        for reg2 in def_i2.iter() {
            if reg1 == *reg2 {
                result.insert(DependenceKind::Reverse);
            }
        }
    }
    // 输出依赖
    for reg1 in def_i1 {
        for reg2 in def_i2.iter() {
            if reg1 == *reg2 {
                result.insert(DependenceKind::Output);
            }
        }
    }
    // 内存相关依赖
    if (i1.is_store(ctx)||i1.is_load(ctx)) && (i2.is_store(ctx)||i2.is_load(ctx)) {
        result.insert(DependenceKind::Memory);
    }
    
    // 控制相关依赖
    if i1.is_branch(ctx) || i2.is_branch(ctx) {
        result.insert(DependenceKind::Control);
    }
    result
}

// 判断是否可以双发射
pub fn dual_emit(ctx: &MirContext, i1: MirInst, i2: MirInst) -> bool {
    // 检查资源冲突
    if i1.is_memory(ctx) && i2.is_memory(ctx) {
        return false; // 不能同时发射两个内存操作
    }
    if i1.is_branch(ctx) && i2.is_branch(ctx) {
        return false; // 不能同时发射两个分支
    }
    if i1.is_fpu(ctx) && i2.is_fpu(ctx) {
        return false; // 不能同时发射两个浮点/向量指令
    }
    if i1.is_multiply(ctx) && i2.is_multiply(ctx) {
        return false; // 不能同时发射两个乘法指令
    }
    // 检查数据依赖
    if get_depend(ctx, i1, i2).contains(&DependenceKind::Flow)
        || get_depend(ctx, i1, i2).contains(&DependenceKind::Output)
    {
        return false;
    }
    true
}

// 更新资源预留表
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Resource {
    pub alu: u8,
    pub mem: u8,
    pub branch: u8,
    pub mul0: u8,
    pub mul1: u8,
    pub div: u8,
    pub fpu0: u8,
    pub fpu1: u8,
}

impl Resource {
    pub fn a53() -> Self {
        Self {
            alu: 2,
            mem: 1,
            branch: 1,
            mul0: 1,
            mul1: 1,
            div: 1,
            fpu0: 1,
            fpu1: 1,
        }
    }

    pub fn init() -> Self {
        Self {
            alu: 0,
            mem: 0,
            branch: 0,
            mul0: 0,
            mul1: 0,
            div: 0,
            fpu0: 0,
            fpu1: 0,
        }
    }

    pub fn unsatisfy(&self, other: Self) -> bool {
        self.alu > other.alu || self.mem > other.mem || 
            self.branch > other.branch || self.mul0 > other.mul0 || 
            self.mul1 > other.mul1 || self.div > other.div ||
            self.fpu0 > other.fpu0 || self.fpu1 > other.fpu1
    }
    pub fn satisfy(&self, other: Self) -> bool {
        self.alu <= other.alu && self.mem <= other.mem && 
            self.branch <= other.branch && self.mul0 <= other.mul0 &&
            self.mul1 <= other.mul1 && self.div <= other.div && 
            self.fpu0 <= other.fpu0 && self.fpu1 <= other.fpu1
    }
}

impl Add for Resource {
    type Output = Self;
    fn add(self, other: Self) -> Self {
        Self {
            alu: self.alu + other.alu,
            mem: self.mem + other.mem,
            branch: self.branch + other.branch,
            mul0: self.mul0 + other.mul0,
            mul1: self.mul1 + other.mul1,
            div: self.div + other.div,
            fpu0: self.fpu0 + other.fpu0,
            fpu1: self.fpu1 + other.fpu1,
        }
    }
}

// 获取延迟
pub fn get_latency(ctx: &MirContext, inst: MirInst) -> usize {
    if inst.is_memory(ctx) {
        return 3;
    }
    if inst.is_fpu(ctx) {
        return match inst.kind(ctx) {
            MirInstKind::Fdiv{..} => 19,
            _ => 4,
        };
    }
    if inst.is_sdiv(ctx) {
        return 10;
    }
    1
}

// 为每种指令类型创建资源预留
pub fn get_resource(ctx: &mut MirContext, inst: MirInst) -> Vec<Resource> {
    let mut tables = Vec::new();

    if inst.is_memory(ctx) {
        tables.push(Resource { mem: 1, ..Resource::init() });
        tables.push(Resource { mem: 1, ..Resource::init() });
        tables.push(Resource { mem: 1, ..Resource::init() });
        return tables;
    }

    if inst.is_branch(ctx) {
        tables.push(Resource { branch: 1, ..Resource::init() });
    }
    
    if inst.is_fpu(ctx) {
        // 浮点指令
        if inst.is_fcvt(ctx) {
            tables.push(Resource { fpu0: 1, ..Resource::init() });
            tables.push(Resource { fpu0: 1, ..Resource::init() });
        } else if inst.is_fmov(ctx) {
            tables.push(Resource { fpu0: 1, ..Resource::init() });
        } else if inst.is_fmultiply(ctx) {
            tables.push(Resource { fpu0: 1, ..Resource::init() });
            tables.push(Resource { fpu0: 1, ..Resource::init() });
            tables.push(Resource { fpu1: 1, ..Resource::init() });
            tables.push(Resource { fpu1: 1, ..Resource::init() });
            tables.push(Resource { fpu1: 1, ..Resource::init() });
        } else if inst.is_sdiv(ctx) {
            for _ in 0..20 {
                tables.push( Resource {fpu0: 1, fpu1: 1, ..Resource::init() });
            }
        } else {
            tables.push(Resource { fpu0: 1, ..Resource::init() });
            tables.push(Resource { fpu0: 1, ..Resource::init() });
            tables.push(Resource { fpu0: 1, ..Resource::init() });
            tables.push(Resource { fpu1: 1, ..Resource::init() });
            tables.push(Resource { fpu1: 1, ..Resource::init() });
        } 
        return tables;
    }

    if inst.is_sdiv(ctx) {
        for _ in 0..20 {
            tables.push(Resource { div: 1, ..Resource::init() });
        }
        return tables;
    }

    if inst.is_multiply(ctx) {
        tables.push(Resource { mul0: 1, ..Resource::init() });
        tables.push(Resource { mul1: 1, ..Resource::init() });
        tables.push(Resource { mul1: 1, ..Resource::init() });
        return tables;
    }
    tables.push(Resource { alu: 1, ..Resource::init() });
    tables
}