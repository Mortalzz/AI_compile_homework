from datetime import timedelta
import difflib
from math import inf
import os
import re
import subprocess
import sys

# 定义全局变量信息
# 定义功能测试用例目录
FUNTICAL_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/functional/")
PERFORMANCE_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/performance/")
TESTDATA_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/testdata/")
HIDDEN_FUNCTIONAL_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/hidden_functional/")
FINAL_PERFORMANCE_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/final_performance/")
LVX_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/lvX/")

# 定义IR输出目录
OUT_DIR = os.path.join(os.path.dirname(__file__) + "/output/")
OUT_DIR_FUNCTIONAL = os.path.join(os.path.dirname(__file__) + "/output/functional/")
OUT_DIR_PERFORMANCE = os.path.join(os.path.dirname(__file__) + "/output/performance/")
OUT_DIR_TESTDATA = os.path.join(os.path.dirname(__file__) + "/output/testdata/")
OUT_DIR_HIDDEN_FUNCTIONAL = os.path.join(os.path.dirname(__file__) + "/output/hidden_functional/")
OUT_DIR_FINAL_PERFORMANCE = os.path.join(os.path.dirname(__file__) + "/output/final_performance/")
OUT_DIR_LVX = os.path.join(os.path.dirname(__file__) + "/output/lvX/")

# 定义sysy库目录
SYSLIB_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/sylib.c")

# 定义编译器路径
SYSC_DBG = os.path.join(os.path.dirname(__file__) + "/../target/debug/compiler")
SYSC = os.path.join(os.path.dirname(__file__) + "/../target/release/compiler")
# 定义编译器参数
options = {"ir": "-ir", "ast": "-ast", "S": "-S", "asm": "-asm", "o": "-o"}

BUILD = "cargo build"

def parse_time(time_str):
    """
    将 "TOTAL: XH-YM-ZS-Wus" 格式的时间字符串转换为 timedelta 对象
    
    参数:
        time_str: 输入的时间字符串
        
    返回:
        timedelta 对象表示的时间
    """
    # 使用正则表达式匹配时间组件
    pattern = r'^TOTAL:\s+(\d+)H-(\d+)M-(\d+)S-(\d+)us$'
    match = re.match(pattern, time_str)
    
    if not match:
        # return timedelta(
        #     hours=0,
        #     minutes=0,
        #     seconds=0,
        #     microseconds=0
        # )
        raise ValueError(f"无效的时间格式: {time_str}")
    
    # 提取各个时间组件
    hours = int(match.group(1))
    minutes = int(match.group(2))
    seconds = int(match.group(3))
    microseconds = int(match.group(4))
    
    # 创建 timedelta 对象
    return timedelta(
        hours=hours,
        minutes=minutes,
        seconds=seconds,
        microseconds=microseconds
    )

def test( testcasedir, filename, opt=False, execute_times={}, dbg = False):
    if dbg:
        return_status = os.system(BUILD)
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    else:
        return_status = os.system(BUILD+" -r")
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    filenames = sorted(os.listdir(testcasedir))
    input_file_name = filename.replace(".sy", ".in")
    need_in = False
    if input_file_name in filenames:
        need_in = True
    in_file = os.path.join(testcasedir, filename)
    out_file = os.path.join(testcasedir, filename.replace(".sy", ".out"))
    ir_file = os.path.join(OUT_DIR, filename.replace(".sy", ".ll"))
    asm_file = os.path.join(OUT_DIR, filename.replace(".sy", ".s"))
    my_compile = f"{SYSC} {in_file} {options['ir']} {ir_file} {options['asm']} {asm_file}"
    if dbg:
        my_compile = f"{SYSC_DBG} {in_file} {options['ir']} {ir_file} {options['asm']} {asm_file}"
    if opt:
        my_compile += " -O1"
    return_status = os.system(my_compile)
    if return_status != 0:
        execute_times[filename] = inf
        print("cmd: ", my_compile)
        print(f"···Testcase: {filename} failed")
        return
    res = subprocess.run(["aarch64-linux-gnu-gcc", "-O0","-static", asm_file, SYSLIB_DIR, "-o", asm_file.replace(".s", "")])
    if res.returncode != 0:
        execute_times[filename] = inf
        print("cmd: \n aarch64-linux-gnu-gcc -static "+asm_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
        print(f"···Testcase : {filename} failed")
        return
    
    # 检查是否需要输入
    if need_in:
        # 打开输入文件并读取内容
        with open(os.path.join(testcasedir, input_file_name), 'r') as infile:
            input_data = infile.read()
            # print(f"···Input Data:\n {input_data}")  # 调试用，打印输入数据
        # 使用 Popen 来运行可执行文件并传递输入
        process = subprocess.Popen(
            ["qemu-aarch64",ir_file.replace(".ll", "")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,  # 使用文本模式处理输入和输出
            encoding='utf-8',  # 保留 encoding='utf-8' 选项
            errors='replace'  # 添加 errors='replace' 选项
        )
        # 传递输入并获取输出
        stdout, stderr = process.communicate(input=input_data)
        returncode = process.returncode
    else:
        # 如果不需要输入，直接运行可执行文件
        res = subprocess.run(["qemu-aarch64",ir_file.replace(".ll", "")], capture_output=True, text=True)
        stdout = res.stdout
        stderr = res.stderr
        returncode = res.returncode
        
    my_answer = str(returncode) + "\n"
    time_info = ""
    if stdout is not None:
        stdout_str = stdout.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stdout content: {stdout_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        else:
            time_info = ""
            clean_stdout = stdout_str
        if clean_stdout != "":
            my_answer = clean_stdout + "\n" + my_answer
    if stderr is not None:
        stderr_str = stderr.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stderr content: {stderr_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        else:
            time_info = ""
            clean_stderr = stderr_str
        timer_pattern = r"Timer.*\nTOTAL:.*"
        time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        if clean_stderr != "" and time_match is None:
            my_answer += clean_stderr + "\n"
    answer = open(out_file, "r").read()
    if my_answer.strip().split() == answer.strip().split():
        print(f"···Testcase: {filename} passed {time_info}")
        execute_times[filename] = parse_time(time_info).total_seconds()
    else:
        execute_times[filename] = inf
        print(f"···Testcase: {filename} failed {time_info}")
        print(f"······Expected Output:\n {answer}")
        print(f"······My Output:\n {my_answer}")

def test_ir( case_dir, filename, opt=False, execute_times={},dbg=False):
    # Cargo build -r
    if dbg:
        return_status = os.system(BUILD)
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    else:
        return_status = os.system(BUILD+" -r")
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    print("···Build success.")
    pass_cnt = 0
    filenames = sorted(os.listdir( case_dir ))
    input_filenames = [filename for filename in filenames if (filename.endswith('.in') and not 'copy' in filename)]
    print(f"···Start to test {filename}")
    input_file_name = filename.replace(".sy", ".in")
    need_in = False
    if input_file_name in input_filenames:
        need_in = True
    in_file = os.path.join(case_dir, filename)
    out_file = os.path.join(case_dir, filename.replace(".sy", ".out"))
    ir_file = os.path.join(OUT_DIR, filename.replace(".sy", ".ll"))
    my_compile = f"{SYSC} {in_file} {options['ir']} {ir_file}"
    if dbg:
        my_compile = f"{SYSC_DBG} {in_file} {options['ir']} {ir_file}"
    if opt:
        my_compile += " -O1"
    return_status = os.system(my_compile)
    if return_status != 0:
        execute_times[filename] = inf
        print("cmd: ", my_compile)
        print(f"···Testcase: {filename} failed")
        return
    print("···Generate IR file success.")
    res = subprocess.run(["clang", "-O0", "--target=aarch64-linux-gnu","-static",ir_file, SYSLIB_DIR, "-o", ir_file.replace(".ll", "")])
    # res = subprocess.run(["clang", "-O0", "--target=aarch64-linux-gnu","-static","-S", ir_file, SYSLIB_DIR])
    if res.returncode != 0:
        execute_times[filename] = inf
        print("cmd: \n clang "+ir_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
        print(f"···Testcase: {filename} failed")
        return
    print("···Compile IR file success.")
        # 检查是否需要输入
    if need_in:
        # 打开输入文件并读取内容
        with open(os.path.join(case_dir, input_file_name), 'r') as infile:
            input_data = infile.read()
            # print(f"···Input Data:\n {input_data}")  # 调试用，打印输入数据
        # 使用 Popen 来运行可执行文件并传递输入
        process = subprocess.Popen(
            ["qemu-aarch64",ir_file.replace(".ll", "")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True  # 使用文本模式处理输入和输出
        )
        # 传递输入并获取输出
        stdout, stderr = process.communicate(input=input_data)
        returncode = process.returncode
    else:
        # 如果不需要输入，直接运行可执行文件
        res = subprocess.run(["qemu-aarch64",ir_file.replace(".ll", "")], capture_output=True, text=True)
        stdout = res.stdout
        stderr = res.stderr
        returncode = res.returncode
    my_answer = str(returncode) + "\n"
    time_info = ""
    if stdout is not None:
        stdout_str = stdout.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stdout content: {stdout_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        else:
            time_info = ""
            clean_stdout = stdout_str
        if clean_stdout != "":
            my_answer = clean_stdout + "\n" + my_answer
    if stderr is not None:
        stderr_str = stderr.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stderr content: {stderr_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        else:
            time_info = ""
            clean_stderr = stderr_str
        timer_pattern = r"Timer.*\nTOTAL:.*"
        time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        if clean_stderr != "" and time_match is None:
            my_answer += clean_stderr + "\n"

    answer = open(out_file, "r").read()
    if my_answer.strip().split() == answer.strip().split():
        print(f"···Testcase {filename} passed {time_info}")
        execute_times[filename] = parse_time(time_info).total_seconds()
    else:
        execute_times[filename] = inf
        print(f"···Testcase {filename} failed {time_info}")
        print(f"······Expected Output:\n {answer[:20]}")
        print(f"······My Output:\n {my_answer[:20]}")

def clang_o2( case_dir, filename, execute_times={}):
    decl_def = """
#include<stdio.h>
#include<stdarg.h>
#include<sys/time.h>
/* Input & output functions */
int getint(),getch(),getarray(int a[]);
float getfloat();
int getfarray(float a[]);

void putint(int a),putch(int a),putarray(int n,int a[]);
void putfloat(float a);
void putfarray(int n, float a[]);

void putf(char a[], ...);

/* Timing function implementation */
struct timeval _sysy_start,_sysy_end;
#define starttime() _sysy_starttime(__LINE__)
#define stoptime()  _sysy_stoptime(__LINE__)
#define _SYSY_N 1024
int _sysy_l1[_SYSY_N],_sysy_l2[_SYSY_N];
int _sysy_h[_SYSY_N], _sysy_m[_SYSY_N],_sysy_s[_SYSY_N],_sysy_us[_SYSY_N];
int _sysy_idx;
__attribute((constructor)) void before_main(); 
__attribute((destructor)) void after_main();
void _sysy_starttime(int lineno);
void _sysy_stoptime(int lineno);

/* Input & output functions */
int getint(){int t; scanf(\"\%d\",&t); return t; }
int getch(){char c; scanf(\"\%c\",&c); return (int)c; }
float getfloat(){
    float n;
    scanf(\"\%a\", &n);
    return n;
}

int getarray(int a[]){
  int n;
  scanf(\"\%d\",&n);
  for(int i=0;i<n;i++)scanf(\"\%d\",&a[i]);
  return n;
}

int getfarray(float a[]) {
    int n;
    scanf(\"\%d\", &n);
    for (int i = 0; i < n; i++) {
        scanf(\"\%a\", &a[i]);
    }
    return n;
}
void putint(int a){ printf(\"\%d\",a);}
void putch(int a){ printf(\"\%c\",a); }
void putarray(int n,int a[]){
  printf(\"\%d:\",n);
  for(int i=0;i<n;i++)printf(\" \%d\",a[i]);
  printf(\"\\n\");
}
void putfloat(float a) {
  printf(\"\%a\", a);
}
void putfarray(int n, float a[]) {
    printf(\"\%d:\", n);
    for (int i = 0; i < n; i++) {
        printf(\" \%a\", a[i]);
    }
    printf(\"\\n\");
}

void putf(char a[], ...) {
    va_list args;
    va_start(args, a);
    vfprintf(stdout, a, args);
    va_end(args);
}

/* Timing function implementation */
__attribute((constructor)) void before_main(){
  for(int i=0;i<_SYSY_N;i++)
    _sysy_h[i] = _sysy_m[i]= _sysy_s[i] = _sysy_us[i] =0;
  _sysy_idx=1;
}  
__attribute((destructor)) void after_main(){
  for(int i=1;i<_sysy_idx;i++){
    fprintf(stderr,\"Timer@\%04d-\%04d: \%dH-\%dM-\%dS-\%dus\\n\",\
      _sysy_l1[i],_sysy_l2[i],_sysy_h[i],_sysy_m[i],_sysy_s[i],_sysy_us[i]);
    _sysy_us[0]+= _sysy_us[i]; 
    _sysy_s[0] += _sysy_s[i]; _sysy_us[0] %= 1000000;
    _sysy_m[0] += _sysy_m[i]; _sysy_s[0] %= 60;
    _sysy_h[0] += _sysy_h[i]; _sysy_m[0] %= 60;
  }
  fprintf(stderr,\"TOTAL: \%dH-\%dM-\%dS-\%dus\\n\",_sysy_h[0],_sysy_m[0],_sysy_s[0],_sysy_us[0]);
}  
void _sysy_starttime(int lineno){
  _sysy_l1[_sysy_idx] = lineno;
  gettimeofday(&_sysy_start,NULL);
}
void _sysy_stoptime(int lineno){
  gettimeofday(&_sysy_end,NULL);
  _sysy_l2[_sysy_idx] = lineno;
  _sysy_us[_sysy_idx] += 1000000 * ( _sysy_end.tv_sec - _sysy_start.tv_sec ) + _sysy_end.tv_usec - _sysy_start.tv_usec;
  _sysy_s[_sysy_idx] += _sysy_us[_sysy_idx] / 1000000 ; _sysy_us[_sysy_idx] %= 1000000;
  _sysy_m[_sysy_idx] += _sysy_s[_sysy_idx] / 60 ; _sysy_s[_sysy_idx] %= 60;
  _sysy_h[_sysy_idx] += _sysy_m[_sysy_idx] / 60 ; _sysy_m[_sysy_idx] %= 60;
  _sysy_idx ++;
}
"""
    decl = """
#include<stdio.h>
#include<stdarg.h>
#include<sys/time.h>
/* Input & output functions */
int getint(),getch(),getarray(int a[]);
float getfloat();
int getfarray(float a[]);

void putint(int a),putch(int a),putarray(int n,int a[]);
void putfloat(float a);
void putfarray(int n, float a[]);

void putf(char a[], ...);

/* Timing function implementation */
struct timeval _sysy_start,_sysy_end;
#define starttime() _sysy_starttime(__LINE__)
#define stoptime()  _sysy_stoptime(__LINE__)
#define _SYSY_N 1024
int _sysy_l1[_SYSY_N],_sysy_l2[_SYSY_N];
int _sysy_h[_SYSY_N], _sysy_m[_SYSY_N],_sysy_s[_SYSY_N],_sysy_us[_SYSY_N];
int _sysy_idx;
__attribute((constructor)) void before_main(); 
__attribute((destructor)) void after_main();
void _sysy_starttime(int lineno);
void _sysy_stoptime(int lineno);
"""
    filenames = sorted(os.listdir( case_dir ))
    input_filenames = [filename for filename in filenames if (filename.endswith('.in') and not 'copy' in filename)]
    filenames = [filename for filename in filenames if (filename.endswith('.sy') and not 'copy' in filename)]
    print(f"\n···Start to test {filename}")
    input_file_name = filename.replace(".sy", ".in")
    need_in = False
    if input_file_name in input_filenames:
        need_in = True
    src_file = os.path.join(case_dir, filename)
    out_file = os.path.join(case_dir, filename.replace(".sy", ".out"))
    asm_file = os.path.join(OUT_DIR, filename.replace(".sy", "_gcc.s"))
    ir_file = os.path.join(OUT_DIR, filename.replace(".sy", "_gcc.ll"))
    # sy -> ir
    clang_ir =  f"clang --target=aarch64-linux-gnu -x c -emit-llvm -S -O2 -w {src_file} -o {ir_file}"
    # sy -> asm
    clang_s = f"clang --target=aarch64-linux-gnu -x c -S -O2 -w -fno-verbose-asm -fno-addrsig -fno-asynchronous-unwind-tables -fno-exceptions -fno-unwind-tables {src_file} -o {asm_file}"

    src_content = ""
    # 读取源文件内容
    with open(src_file, 'r') as f:
        src_content = f.read()

    # 在源文件开头插入声明
    src_content_with_declarations = decl + src_content

    # 写回修改后的内容
    with open(src_file, 'w') as f:
        f.write(src_content_with_declarations)
    return_status = os.system(clang_ir)
    if return_status != 0:
        with open(src_file, 'w') as f:
            f.write(src_content)
        print("cmd: ", clang_ir)
        print(f"···Testcase: {filename} failed to generate IR file.")
        exit(1)
    with open(src_file, 'w') as f:
        f.write(src_content)
    print("[clang]···Generate IR file success.")
    
    # 读取源文件内容
    with open(src_file, 'r') as f:
        src_content = f.read()

    # 在源文件开头插入声明
    src_content_with_declarations = decl + src_content

    # 写回修改后的内容
    with open(src_file, 'w') as f:
        f.write(src_content_with_declarations)
    return_status = os.system(clang_s)
    if return_status != 0:
        with open(src_file, 'w') as f:
            f.write(src_content)
        print("cmd: ", clang_s)
        print(f"···Testcase: {filename} failed to generate ASM file.")
        exit(1)
    with open(src_file, 'w') as f:
        f.write(src_content)
    print("[clang]···Generate ASM file success.")
    
    src_content = ""
    # 读取源文件内容
    with open(src_file, 'r') as f:
        src_content = f.read()

    # 在源文件开头插入声明
    src_content_with_declarations = decl_def + src_content

    # 写回修改后的内容
    with open(src_file, 'w') as f:
        f.write(src_content_with_declarations)
    
    gcc = f"clang --target=aarch64-linux-gnu -static -O2 -w -x c {src_file} -o {asm_file.replace('.s', '')}"
    # gcc = f"aarch64-linux-gnu-gcc -static -O2 -w -x c {src_file} -o {asm_file.replace('.s', '')}"
    res = os.system(gcc)
    if res != 0:
        with open(src_file, 'w') as f:
            f.write(src_content)
        print(f"cmd: \n {gcc}")
        print(f"···Testcase : {filename} failed")
        exit(1)
    print("[gcc]···Compile ASM file success.")
    with open(src_file, 'w') as f:
        f.write(src_content)
    
    # 检查是否需要输入
    if need_in:
        # 打开输入文件并读取内容
        with open(os.path.join(case_dir, input_file_name), 'r') as infile:
            input_data = infile.read()
        # 使用 Popen 来运行可执行文件并传递输入
        process = subprocess.Popen(
            ["qemu-aarch64",ir_file.replace(".ll", "")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True  # 使用文本模式处理输入和输出
        )
        # 传递输入并获取输出
        stdout, stderr = process.communicate(input=input_data)
        returncode = process.returncode
    else:
        # 如果不需要输入，直接运行可执行文件
        res = subprocess.run(["qemu-aarch64",ir_file.replace(".ll", "")], capture_output=True, text=True)
        stdout = res.stdout
        stderr = res.stderr
        returncode = res.returncode
        
    my_answer = str(returncode) + "\n"
    time_info = ""
    if stdout is not None:
        stdout_str = stdout.strip()  # 将bytes转换为字符串
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$' # 匹配时间模式
        time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        else:
            time_info = ""
            clean_stdout = stdout_str
        if clean_stdout != "":
            my_answer = clean_stdout + "\n" + my_answer
    if stderr is not None:
        stderr_str = stderr.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stderr content: \n{stderr_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        else:
            time_info = ""
            clean_stderr = stderr_str
        timer_pattern = r"Timer.*\nTOTAL:.*"
        time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        if clean_stderr != "" and time_match is None:
            my_answer += clean_stderr + "\n"
    print(f"···Testcase : {filename} passed {time_info}")
    execute_times[filename] = parse_time(time_info).total_seconds()

def test_c( testcasedir, filename, opt=False, execute_times={}, dbg = False):
    if dbg:
        return_status = os.system(BUILD)
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    else:
        return_status = os.system(BUILD+" -r")
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    filenames = sorted(os.listdir(testcasedir))
    input_file_name = filename.replace(".c", ".in")
    need_in = False
    if input_file_name in filenames:
        need_in = True
    in_file = os.path.join(testcasedir, filename)
    out_file = os.path.join(testcasedir, filename.replace(".c", ".out"))
    ir_file = os.path.join(OUT_DIR, filename.replace(".c", ".ll"))
    asm_file = os.path.join(OUT_DIR, filename.replace(".c", ".s"))
    my_compile = f"{SYSC} {in_file} {options['ir']} {ir_file} {options['asm']} {asm_file}"
    if dbg:
        my_compile = f"{SYSC_DBG} {in_file} {options['ir']} {ir_file} {options['asm']} {asm_file}"
    if opt:
        my_compile += " -O1"
    return_status = os.system(my_compile)
    if return_status != 0:
        execute_times[filename] = inf
        print("cmd: ", my_compile)
        print(f"···Testcase: {filename} failed")
        return
    res = subprocess.run(["aarch64-linux-gnu-gcc", "-O0","-static", asm_file, SYSLIB_DIR, "-o", asm_file.replace(".s", "")])
    if res.returncode != 0:
        execute_times[filename] = inf
        print("cmd: \n aarch64-linux-gnu-gcc -static "+asm_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
        print(f"···Testcase : {filename} failed")
        return
    
    # 检查是否需要输入
    if need_in:
        # 打开输入文件并读取内容
        with open(os.path.join(testcasedir, input_file_name), 'r') as infile:
            input_data = infile.read()
            # print(f"···Input Data:\n {input_data}")  # 调试用，打印输入数据
        # 使用 Popen 来运行可执行文件并传递输入
        process = subprocess.Popen(
            ["qemu-aarch64",ir_file.replace(".ll", "")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,  # 使用文本模式处理输入和输出
            encoding='utf-8',  # 保留 encoding='utf-8' 选项
            errors='replace'  # 添加 errors='replace' 选项
        )
        # 传递输入并获取输出
        stdout, stderr = process.communicate(input=input_data)
        returncode = process.returncode
    else:
        # 如果不需要输入，直接运行可执行文件
        res = subprocess.run(["qemu-aarch64",ir_file.replace(".ll", "")], capture_output=True, text=True)
        stdout = res.stdout
        stderr = res.stderr
        returncode = res.returncode
        
    my_answer = str(returncode) + "\n"
    time_info = ""
    if stdout is not None:
        stdout_str = stdout.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stdout content: {stdout_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        else:
            time_info = ""
            clean_stdout = stdout_str
        if clean_stdout != "":
            my_answer = clean_stdout + "\n" + my_answer
    if stderr is not None:
        stderr_str = stderr.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stderr content: {stderr_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        else:
            time_info = ""
            clean_stderr = stderr_str
        timer_pattern = r"Timer.*\nTOTAL:.*"
        time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        if clean_stderr != "" and time_match is None:
            my_answer += clean_stderr + "\n"
    answer = open(out_file, "r").read()
    if my_answer.strip().split() == answer.strip().split():
        print(f"···Testcase: {filename} passed {time_info}")
        execute_times[filename] = parse_time(time_info).total_seconds()
    else:
        execute_times[filename] = inf
        print(f"···Testcase: {filename} failed {time_info}")
        print(f"······Expected Output:\n {answer}")
        print(f"······My Output:\n {my_answer}")

def test_ir_c( case_dir, filename, opt=False, execute_times={},dbg=False):
    # Cargo build -r
    if dbg:
        return_status = os.system(BUILD)
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    else:
        return_status = os.system(BUILD+" -r")
        if return_status != 0:
            print("···Build failed, please check the build process.")
            return
    print("···Build success.")
    pass_cnt = 0
    filenames = sorted(os.listdir( case_dir ))
    input_filenames = [filename for filename in filenames if (filename.endswith('.in') and not 'copy' in filename)]
    print(f"···Start to test {filename}")
    input_file_name = filename.replace(".c", ".in")
    need_in = False
    if input_file_name in input_filenames:
        need_in = True
    in_file = os.path.join(case_dir, filename)
    out_file = os.path.join(case_dir, filename.replace(".c", ".out"))
    ir_file = os.path.join(OUT_DIR, filename.replace(".c", ".ll"))
    my_compile = f"{SYSC} {in_file} {options['ir']} {ir_file}"
    if dbg:
        my_compile = f"{SYSC_DBG} {in_file} {options['ir']} {ir_file}"
    if opt:
        my_compile += " -O1"
    return_status = os.system(my_compile)
    if return_status != 0:
        execute_times[filename] = inf
        print("cmd: ", my_compile)
        print(f"···Testcase: {filename} failed")
        return
    print("···Generate IR file success.")
    res = subprocess.run(["clang", "-O0", "--target=aarch64-linux-gnu","-static",ir_file, SYSLIB_DIR, "-o", ir_file.replace(".ll", "")])
    # res = subprocess.run(["clang", "-O0", "--target=aarch64-linux-gnu","-static","-S", ir_file, SYSLIB_DIR])
    if res.returncode != 0:
        execute_times[filename] = inf
        print("cmd: \n clang "+ir_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
        print(f"···Testcase: {filename} failed")
        return
    print("···Compile IR file success.")
        # 检查是否需要输入
    if need_in:
        # 打开输入文件并读取内容
        with open(os.path.join(case_dir, input_file_name), 'r') as infile:
            input_data = infile.read()
            # print(f"···Input Data:\n {input_data}")  # 调试用，打印输入数据
        # 使用 Popen 来运行可执行文件并传递输入
        process = subprocess.Popen(
            ["qemu-aarch64",ir_file.replace(".ll", "")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True  # 使用文本模式处理输入和输出
        )
        # 传递输入并获取输出
        stdout, stderr = process.communicate(input=input_data)
        returncode = process.returncode
    else:
        # 如果不需要输入，直接运行可执行文件
        res = subprocess.run(["qemu-aarch64",ir_file.replace(".ll", "")], capture_output=True, text=True)
        stdout = res.stdout
        stderr = res.stderr
        returncode = res.returncode
    my_answer = str(returncode) + "\n"
    time_info = ""
    if stdout is not None:
        stdout_str = stdout.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stdout content: {stdout_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        else:
            time_info = ""
            clean_stdout = stdout_str
        if clean_stdout != "":
            my_answer = clean_stdout + "\n" + my_answer
    if stderr is not None:
        stderr_str = stderr.strip()  # 将bytes转换为字符串
        # 使用正则表达式匹配时间模式
        # print(f"DEBUG stderr content: {stderr_str}")  # 调试用
        time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        # 分离时间信息和剩余输出
        if time_match:
            time_info = time_match.group() + "\n"
            # 移除已匹配的时间信息
            clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        else:
            time_info = ""
            clean_stderr = stderr_str
        timer_pattern = r"Timer.*\nTOTAL:.*"
        time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        if clean_stderr != "" and time_match is None:
            my_answer += clean_stderr + "\n"

    answer = open(out_file, "r").read()
    if my_answer.strip().split() == answer.strip().split():
        print(f"···Testcase {filename} passed {time_info}")
        execute_times[filename] = parse_time(time_info).total_seconds()
    else:
        execute_times[filename] = inf
        print(f"···Testcase {filename} failed {time_info}")
        print(f"······Expected Output:\n {answer[:20]}")
        print(f"······My Output:\n {my_answer[:20]}")


if __name__ == '__main__':
    casemap = {
        "-f": FUNTICAL_DIR,
        "-hf": HIDDEN_FUNCTIONAL_DIR,
        "-p": PERFORMANCE_DIR,
        "-fp": FINAL_PERFORMANCE_DIR,
        "-t": TESTDATA_DIR,
        "-l": LVX_DIR
    }
    dir = sys.argv[1]
    filename = sys.argv[2]
    opt = False
    ir = False
    gcc = False
    dbg = False
    os.system("python3 ./testbench/clear.py -without_cargo_clean")
    if "-O1" in sys.argv:
        opt = True
    if "-ir" in sys.argv:
        ir = True
    if "-g" in sys.argv:
        gcc = True
    if "-d" in sys.argv:
        dbg = True
    my_times = {}
    gcc_times = {}
    if gcc:
        clang_o2(casemap[dir], filename, gcc_times)
    if ir:
        if dir == "-l":
            test_ir_c(casemap[dir], filename, opt, my_times, dbg)
        else:
            test_ir(casemap[dir], filename, opt, my_times, dbg)
    elif dir in casemap.keys():
        if dir == "-l":
            test_c(casemap[dir], filename, opt, my_times, dbg)
        else:
            test(casemap[dir], filename, opt, my_times, dbg)
    else:
        print("Invalid option")
        print("In dir syscompiler Usage: python ./testbench/run.py [-f|-hf|-p|-fp|-t] filename [-O1]")
    print(f"···Testcase: {filename}")
    print(f"······My Time: { my_times[filename] }")
    if gcc:
        print(f"······GCC Time: { gcc_times[filename] }")
        print(f"······Score: { 100*(gcc_times[filename]+1e-10)/(my_times[filename] + 1e-10):.2f}")