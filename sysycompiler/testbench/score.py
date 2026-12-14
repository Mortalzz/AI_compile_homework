import difflib
from math import inf, log10
import os
import re
import subprocess
import sys
from datetime import timedelta
import csv
import pandas as pd


# 定义全局变量信息
# 定义功能测试用例目录
FUNTICAL_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/functional/")
PERFORMANCE_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/performance/")
TESTDATA_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/testdata/")
HIDDEN_FUNCTIONAL_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/hidden_functional/")
FINAL_PERFORMANCE_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/final_performance/")

# 定义输出目录
OUT_DIR = os.path.join(os.path.dirname(__file__) + "/output/")
OUT_DIR_FUNCTIONAL = os.path.join(os.path.dirname(__file__) + "/output/functional/")
OUT_DIR_PERFORMANCE = os.path.join(os.path.dirname(__file__) + "/output/performance/")
OUT_DIR_TESTDATA = os.path.join(os.path.dirname(__file__) + "/output/testdata/")
OUT_DIR_HIDDEN_FUNCTIONAL = os.path.join(os.path.dirname(__file__) + "/output/hidden_functional/")
OUT_DIR_FINAL_PERFORMANCE = os.path.join(os.path.dirname(__file__) + "/output/final_performance/")

# 定义sysy库目录
SYSLIB_DIR = os.path.join(os.path.dirname(__file__) + "/../testcase/sylib.c")

# 定义编译器路径
SYSC = os.path.join(os.path.dirname(__file__) + "/../target/release/compiler")
# 定义编译器参数
options = {"ir": "-ir", "ast": "-ast", "S": "-S", "asm": "-asm", "o": "-o"}

BUILD = "cargo build -r"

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

def test_ir( case_dir, out_dir, with_opt= False, execute_times = {}):
    
    # Cargo build -r
    return_status = os.system(BUILD)
    if return_status != 0:
        print("···Build failed, please check the build process.")
        exit(1)
    print("···Build success.")
    cnt = 0
    pass_cnt = 0
    failed_file = []
    filenames = sorted(os.listdir( case_dir ))
    input_filenames = [filename for filename in filenames if (filename.endswith('.in') and not 'copy' in filename)]
    filenames = [filename for filename in filenames if (filename.endswith('.sy') and not 'copy' in filename)]
    total_cnt = len(filenames)
    
    for filename in filenames:
        print(f"\n···Start to test {filename}")
        input_file_name = filename.replace(".sy", ".in")
        need_in = False
        if input_file_name in input_filenames:
            need_in = True
        in_file = os.path.join(case_dir, filename)
        out_file = os.path.join(case_dir, filename.replace(".sy", ".out"))
        ir_file = os.path.join(out_dir, filename.replace(".sy", ".ll"))
        # compiler infile -ir irfile
        my_compile = f"{SYSC} {in_file} {options['ir']} {ir_file}"
        if with_opt:
            my_compile += " -O1"
        return_status = os.system(my_compile)
        if return_status != 0:
            print("cmd: ", my_compile)
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
            execute_times[filename.split("\\")[-1]] = inf
            continue
        print("···Generate IR file success.")
        res = subprocess.run(["clang", "--target=aarch64-linux-gnu", "-static","-O0",ir_file, SYSLIB_DIR, "-o", ir_file.replace(".ll", "")])
        if res.returncode != 0:
            print("cmd: \nclang --target=aarch64-linux-gnu -O0 -static "+ir_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
            execute_times[filename.split("\\")[-1]] = inf
            continue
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
                text=True, # 使用文本模式处理输入和输出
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
        # time_info = ""
        # if stdout is not None:
        #     stdout_str = stdout.strip()  # 将bytes转换为字符串
        #     # 使用正则表达式匹配时间模式
        #     # print(f"DEBUG stdout content: \n{stdout_str}")  # 调试用
        #     time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        #     time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        #     # 分离时间信息和剩余输出
        #     if time_match:
        #         time_info = time_match.group() + "\n"
        #         # 移除已匹配的时间信息
        #         clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        #     else:
        #         time_info = ""
        #         clean_stdout = stdout_str
        #     if clean_stdout != "":
        #         my_answer = clean_stdout + "\n" + my_answer
        # if stderr is not None:
        #     stderr_str = stderr.strip()  # 将bytes转换为字符串
        #     # 使用正则表达式匹配时间模式
        #     time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        #     time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        #     # 分离时间信息和剩余输出
        #     if time_match:
        #         time_info = time_match.group() + "\n"
        #         # 移除已匹配的时间信息
        #         clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        #     else:
        #         time_info = ""
        #         clean_stderr = stderr_str
        #     timer_pattern = r"Timer.*\nTOTAL:.*"
        #     time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        #     if clean_stderr != "" and time_match is None:
        #         my_answer += clean_stderr + "\n"
        time_info = ""
        timer_pattern = r"TOTAL:\s*\d+H-\d+M-\d+S-\d+us"

        stderr_str = stderr.strip()
        # 优先检查stderr
        if stderr is not None:
            time_match = re.search(timer_pattern, stderr_str)
            if time_match:
                time_info = time_match.group()

        stdout_str = stdout.strip()
        # 如果stderr中没有，检查stdout
        if not time_info and stdout is not None:
            time_match = re.search(timer_pattern, stdout_str)
            if time_match:
                time_info = time_match.group()

        # 如果仍然没有，使用默认值
        if not time_info:
            print(f"警告: {testcase} 未找到时间信息")
            exit(0)

        # 清理其他输出
        clean_stdout = re.sub(timer_pattern, '', stdout_str).strip() if stdout is not None else ""
        clean_stderr = re.sub(timer_pattern, '', stderr_str).strip() if stderr is not None else ""
        my_answer = clean_stdout + "\n" + my_answer
        
        answer = open(out_file, "r").read()
        if my_answer.strip().split() == answer.strip().split():
            execute_times[filename.split('\\')[-1]] = parse_time(time_info).total_seconds()
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} passed {time_info}")
            pass_cnt += 1
        else:
            execute_times[filename.split('\\')[-1]] = inf
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed {time_info}")
            print(f"······Expected Output:\n {answer}")
            print(f"······My Output:\n {my_answer}")
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
            # break
        cnt += 1
    print(f"···Passed: {pass_cnt}/{cnt}")
    print(f"···Failed: {len(failed_file)}")
    print(f"···Failed Files: {failed_file}")

def test_asm( case_dir, out_dir, with_opt=False, execute_times = {}):
    # Cargo build -r
    return_status = os.system(BUILD)
    if return_status != 0:
        print("···Build failed, please check the build process.")
        return
    print("···Build success.")
    cnt = 0
    pass_cnt = 0
    failed_file = []
    filenames = sorted(os.listdir( case_dir ))
    input_filenames = [filename for filename in filenames if (filename.endswith('.in') and not 'copy' in filename)]
    filenames = [filename for filename in filenames if (filename.endswith('.sy') and not 'copy' in filename)]
    total_cnt = len(filenames)
    
    for filename in filenames:
        print(f"\n···Start to test {filename}")
        input_file_name = filename.replace(".sy", ".in")
        need_in = False
        if input_file_name in input_filenames:
            need_in = True
        in_file = os.path.join(case_dir, filename)
        out_file = os.path.join(case_dir, filename.replace(".sy", ".out"))
        ir_file = os.path.join(out_dir, filename.replace(".sy", ".ll"))
        asm_file = os.path.join(out_dir, filename.replace(".sy", ".s"))
        my_compile = f"{SYSC} {in_file} {options['asm']} {asm_file}"
        if with_opt:
            my_compile += " -O1"
        return_status = os.system(my_compile)
        if return_status != 0:
            print("cmd: ", my_compile)
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
            execute_times[filename.split("\\")[-1]] = inf
            continue
        print("···Generate ASM file success.")
        res = subprocess.run(["aarch64-linux-gnu-gcc", "-static", "-O0", asm_file, SYSLIB_DIR, "-o", asm_file.replace(".s", "")])
        if res.returncode != 0:
            print("cmd: \n aarch64-linux-gnu-gcc -static -O0 "+asm_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
            execute_times[filename.split("\\")[-1]] = inf
            continue
        print("···Compile ASM file success.")
        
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
        # time_info = ""
        # if stdout is not None:
        #     stdout_str = stdout.strip()  # 将bytes转换为字符串
        #     # 使用正则表达式匹配时间模式
        #     # print(f"DEBUG stdout content: \n{stdout_str}")  # 调试用
        #     time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        #     time_match = re.search(time_pattern, stdout_str, re.MULTILINE)
        #     # 分离时间信息和剩余输出
        #     if time_match:
        #         time_info = time_match.group() + "\n"
        #         # 移除已匹配的时间信息
        #         clean_stdout = re.sub(time_pattern, '', stdout_str).strip()
        #     else:
        #         time_info = ""
        #         clean_stdout = stdout_str
        #     if clean_stdout != "":
        #         my_answer = clean_stdout + "\n" + my_answer
        # if stderr is not None:
        #     stderr_str = stderr.strip()  # 将bytes转换为字符串
        #     # 使用正则表达式匹配时间模式
        #     # print(f"DEBUG stderr content: \n{stderr_str}")  # 调试用
        #     time_pattern = r'^TOTAL:\s+\d+H-\d+M-\d+S-\d+us$'
        #     time_match = re.search(time_pattern, stderr_str, re.MULTILINE)
        #     # 分离时间信息和剩余输出
        #     if time_match:
        #         time_info = time_match.group() + "\n"
        #         # 移除已匹配的时间信息
        #         clean_stderr = re.sub(time_pattern, '', stderr_str).strip()
        #     else:
        #         time_info = ""
        #         clean_stderr = stderr_str
        #     timer_pattern = r"Timer.*\nTOTAL:.*"
        #     time_match = re.search(timer_pattern, stderr_str, re.MULTILINE)
        #     if clean_stderr != "" and time_match is None:
        #         my_answer += clean_stderr + "\n"
        # 替换为以下代码
        time_info = ""
        timer_pattern = r"TOTAL:\s*\d+H-\d+M-\d+S-\d+us"

        stderr_str = stderr.strip()
        # 优先检查stderr
        if stderr is not None:
            time_match = re.search(timer_pattern, stderr_str)
            if time_match:
                time_info = time_match.group()

        stdout_str = stdout.strip()
        # 如果stderr中没有，检查stdout
        if not time_info and stdout is not None:
            time_match = re.search(timer_pattern, stdout_str)
            if time_match:
                time_info = time_match.group()

        # 如果仍然没有，使用默认值
        if not time_info:
            print(f"警告: {testcase} 未找到时间信息")
            time_info = "0H-0M-0S-0us"

        # 清理其他输出
        clean_stdout = re.sub(timer_pattern, '', stdout_str).strip() if stdout is not None else ""
        clean_stderr = re.sub(timer_pattern, '', stderr_str).strip() if stderr is not None else ""
        my_answer = clean_stdout + "\n" + my_answer

        answer = open(out_file, "r").read()
        if my_answer.strip().split() == answer.strip().split():
            execute_times[filename.split('\\')[-1]] = parse_time(time_info).total_seconds()
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} passed {time_info}")
            pass_cnt += 1
        else:
            execute_times[filename.split('\\')[-1]] = inf
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed {time_info}")
            print(f"······Expected Output:\n {answer}")
            print(f"······My Output:\n {my_answer}")
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
            # break
        cnt += 1
    print(f"···Passed: {pass_cnt}/{cnt}")
    print(f"···Failed: {len(failed_file)}")
    print(f"···Failed Files: {failed_file}")
    
def clang_o2( case_dir, out_dir, execute_times={}):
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
    total_cnt = len(filenames)
    cnt = 0
    for filename in filenames:
        # if filename != "transpose0.sy":
        #     continue
        print(f"\n···Start to test {filename}")
        input_file_name = filename.replace(".sy", ".in")
        need_in = False
        if input_file_name in input_filenames:
            need_in = True
        src_file = os.path.join(case_dir, filename)
        out_file = os.path.join(case_dir, filename.replace(".sy", ".out"))
        asm_file = os.path.join(out_dir, filename.replace(".sy", ".s"))
        ir_file = os.path.join(out_dir, filename.replace(".sy", ".ll"))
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
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed to generate IR file.")
            exit(1)
        with open(src_file, 'w') as f:
            f.write(src_content)
        print("[clang]···Generate IR file success.")
        
        src_content = ""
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
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed to generate ASM file.")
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
        res = os.system(gcc)
        if res != 0:
            with open(src_file, 'w') as f:
                f.write(src_content)
            print(f"cmd: \n {gcc}")
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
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
            
        time_info = ""
        timer_pattern = r"TOTAL:\s+\d+H-\d+M-\d+S-\d+us"

        # 优先从 stderr 中提取时间信息（这是正常位置）
        if stderr is not None:
            stderr_str = stderr.strip()
            time_match = re.search(timer_pattern, stderr_str)
            if time_match:
                time_info = time_match.group()

        # 如果 stderr 中没有，再尝试从 stdout 中查找（异常情况）
        if not time_info and stdout is not None:
            stdout_str = stdout.strip()
            time_match = re.search(timer_pattern, stdout_str)
            if time_match:
                time_info = time_match.group()
        if not time_info:
            print(f"警告: {testcase} 未找到时间信息")
            exit(0)
    
        print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} passed {time_info}")
        execute_times[filename.split('\\')[-1]] = parse_time(time_info).total_seconds()
        cnt += 1

if "__main__" == __name__:
    testlayer = sys.argv[1]
    testcase = sys.argv[2]
    opt = False
    if "-O1" in sys.argv:
        opt = True
    casemap = {
        "-f": FUNTICAL_DIR,
        "-hf": HIDDEN_FUNCTIONAL_DIR,
        "-p": PERFORMANCE_DIR,
        "-fp": FINAL_PERFORMANCE_DIR,
        "-t": TESTDATA_DIR
    }
    outmap = {
        "-f": OUT_DIR_FUNCTIONAL,
        "-hf": OUT_DIR_HIDDEN_FUNCTIONAL,
        "-p": OUT_DIR_PERFORMANCE,
        "-fp": OUT_DIR_FINAL_PERFORMANCE,
        "-t": OUT_DIR_TESTDATA
    }
    gcc = False
    if "-g" in sys.argv:
        gcc = True
    gcc_times = {}
    my_times = {}
    os.system("python3 ./testbench/clear.py -without_cargo_clean")
    if gcc:
        clang_o2(casemap[testcase], outmap[testcase], gcc_times)
        with open(f'./testbench/gcc{testcase}.csv', 'w', newline='') as csvfile:
            csvwriter = csv.writer(csvfile)
            # 写入表头
            csvwriter.writerow(['Filename', 'GCC Time'])
            for filename in gcc_times.keys():
                csvwriter.writerow([filename, gcc_times[filename]])
    # gcc_times = pd.read_csv(f'./testbench/gcc{testcase}.csv', header=None, index_col=0).to_dict()[1]
    # print(f"···GCC Time: {gcc_times}")
    # # 读取CSV文件到DataFrame
    df = pd.read_csv(f'./testbench/gcc{testcase}.csv', header=None, index_col=0)
    # 去掉第一行
    df = df.drop(df.index[0])
    # 将第二列转换为浮点数
    df[1] = df[1].astype(float)
    # 将DataFrame转换为字典
    gcc_times = df.to_dict()[1]
    # print(f"···GCC Time: {gcc_times}")
    
    if testlayer == "-I":
        test_ir(casemap[testcase], outmap[testcase], opt, my_times)
        # test_ir_functional()
    elif testlayer == "-S":
        test_asm(casemap[testcase], outmap[testcase], opt, my_times)
    else:
        print("···Invalid test layer.")
        print("In dir sysycompiler Usage: python ./testbench/test.py [-I|-S] [-f|-hf|-p|-fp|-t] [-O1]")
        print("···-I: Test IR generation")
        print("···-S: Test ASM generation")
        print("···-f: Test functional testcases")
        print("···-hf: Test hidden functional testcases")
        print("···-p: Test performance testcases")
        print("···-fp: Test final performance testcases")
        print("···-t: Test testdata testcases")
        print("···-O1: Enable optimization 可选")
    
    scores = {}
    total_scores = 0
    with open(f'./testbench/scores{testcase}.csv', 'w', newline='') as csvfile:
        csvwriter = csv.writer(csvfile)
        # 写入表头
        csvwriter.writerow(['Filename', 'GCC Time', 'My Time', 'Score'])

        for filename in gcc_times.keys():
            scores[filename] = min(100, 100 * ((gcc_times[filename] + 1e-10) / (my_times[filename] + 1e-10)))
            if my_times[filename] == 0:
                str = "invalid"
                print(f"[{filename:<30}]: {gcc_times[filename]:<15.10f} {str} {str}")
            else:
                print(f"[{filename:<30}]: {gcc_times[filename]:<15.10f} {my_times[filename]:<15.10f} {scores[filename]:<15.10f}")
            # 写入每一行数据
            csvwriter.writerow([filename, gcc_times[filename], my_times[filename], scores[filename]])
            total_scores += log10(scores[filename])
    total_scores = 10**(total_scores / len(scores))
    print(f"Total Score: {total_scores}")

    