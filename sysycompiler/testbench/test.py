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
SYSC = os.path.join(os.path.dirname(__file__) + "/../target/release/compiler")
# 定义编译器参数
options = {"ir": "-ir", "ast": "-ast", "S": "-S", "asm": "-asm", "o": "-o"}

BUILD = "cargo build -r"

def test_ir( case_dir, out_dir, with_opt= False):
    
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
            break
        print("···Generate IR file success.")
        res = subprocess.run(["clang",ir_file, SYSLIB_DIR, "-o", ir_file.replace(".ll", "")])
        if res.returncode != 0:
            print("cmd: \nclang "+ir_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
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
                [ir_file.replace(".ll", "")],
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
            res = subprocess.run([ir_file.replace(".ll", "")], capture_output=True, text=True)
            stdout = res.stdout
            stderr = res.stderr
            returncode = res.returncode
        my_answer = str(returncode) + "\n"
        time_info = ""
        if stdout is not None:
            stdout_str = stdout.strip()  # 将bytes转换为字符串
            # 使用正则表达式匹配时间模式
            # print(f"DEBUG stdout content: \n{stdout_str}")  # 调试用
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

        answer = open(out_file, "r").read()
        if my_answer.strip().split() == answer.strip().split():
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} passed {time_info}")
            pass_cnt += 1
        else:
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

def test_asm( case_dir, out_dir, with_opt=False ):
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
        # if filename == "24_array_only.sy":
        #     continue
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
            continue
        print("···Generate ASM file success.")
        res = subprocess.run(["aarch64-linux-gnu-gcc", "-static", asm_file, SYSLIB_DIR, "-o", asm_file.replace(".s", "")])
        if res.returncode != 0:
            print("cmd: \n aarch64-linux-gnu-gcc -static "+asm_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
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
        time_info = ""
        if stdout is not None:
            stdout_str = stdout.strip()  # 将bytes转换为字符串
            # 使用正则表达式匹配时间模式
            # print(f"DEBUG stdout content: \n{stdout_str}")  # 调试用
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

        answer = open(out_file, "r").read()
        if my_answer.strip().split() == answer.strip().split():
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} passed {time_info}")
            pass_cnt += 1
        else:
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
    
def test_asm_c( case_dir, out_dir, with_opt=False ):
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
    filenames = [filename for filename in filenames if (filename.endswith('.c') and not 'copy' in filename)]
    total_cnt = len(filenames)
    
    for filename in filenames:
        print(f"\n···Start to test {filename}")
        input_file_name = filename.replace(".c", ".in")
        need_in = False
        # if filename == "24_array_only.sy":
        #     continue
        if input_file_name in input_filenames:
            need_in = True
        in_file = os.path.join(case_dir, filename)
        out_file = os.path.join(case_dir, filename.replace(".c", ".out"))
        ir_file = os.path.join(out_dir, filename.replace(".c", ".ll"))
        asm_file = os.path.join(out_dir, filename.replace(".c", ".s"))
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
            continue
        print("···Generate ASM file success.")
        res = subprocess.run(["aarch64-linux-gnu-gcc", "-static", asm_file, SYSLIB_DIR, "-o", asm_file.replace(".s", "")])
        if res.returncode != 0:
            print("cmd: \n aarch64-linux-gnu-gcc -static "+asm_file+" "+SYSLIB_DIR+" -o "+ir_file.replace(".ll", ""))
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} failed")
            cnt += 1
            failed_file.append(filename)
            print(f"···Failed File: {filename}")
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
        time_info = ""
        if stdout is not None:
            stdout_str = stdout.strip()  # 将bytes转换为字符串
            # 使用正则表达式匹配时间模式
            # print(f"DEBUG stdout content: \n{stdout_str}")  # 调试用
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

        answer = open(out_file, "r").read()
        if my_answer.strip().split() == answer.strip().split():
            print(f"···Testcase {cnt + 1}/{total_cnt}: {filename} passed {time_info}")
            pass_cnt += 1
        else:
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
        "-t": TESTDATA_DIR,
        "-l": LVX_DIR
    }
    outmap = {
        "-f": OUT_DIR_FUNCTIONAL,
        "-hf": OUT_DIR_HIDDEN_FUNCTIONAL,
        "-p": OUT_DIR_PERFORMANCE,
        "-fp": OUT_DIR_FINAL_PERFORMANCE,
        "-t": OUT_DIR_TESTDATA,
        "-l": OUT_DIR_LVX
    }
    os.system("python3 ./testbench/clear.py -without_cargo_clean")
    if testlayer == "-I":
        if testcase == "-l":
            pass
            # test_ir_lvx(casemap[testcase], outmap[testcase], opt)
        else:
            test_ir(casemap[testcase], outmap[testcase], opt)
        
        # test_ir_functional()
    elif testlayer == "-S":
        if testcase == "-l":
            pass
            test_asm_c(casemap[testcase], outmap[testcase], opt)
        else:
            test_asm(casemap[testcase], outmap[testcase], opt)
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
    