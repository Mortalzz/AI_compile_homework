import os
import sys

# 定义全局变量信息
# 定义功能测试用例目录
FUNTICAL_DIR = os.path.join(os.path.dirname(__file__), "../testcase/functional/")
PERFORMANCE_DIR = os.path.join(os.path.dirname(__file__), "../testcase/performance/")
TESTDATA_DIR = os.path.join(os.path.dirname(__file__), "../testcase/testdata/")
HIDDEN_FUNCTIONAL_DIR = os.path.join(os.path.dirname(__file__), "../testcase/hidden_functional/")
FINAL_PERFORMANCE_DIR = os.path.join(os.path.dirname(__file__), "../testcase/final_performance/")

# 定义IR输出目录
OUT_DIR = os.path.join(os.path.dirname(__file__), "output/")
OUT_DIR_FUNCTIONAL = os.path.join(os.path.dirname(__file__), "output/functional/")
OUT_DIR_PERFORMANCE = os.path.join(os.path.dirname(__file__), "output/performance/")
OUT_DIR_TESTDATA = os.path.join(os.path.dirname(__file__), "output/testdata/")
OUT_DIR_HIDDEN_FUNCTIONAL = os.path.join(os.path.dirname(__file__), "output/hidden_functional/")
OUT_DIR_FINAL_PERFORMANCE = os.path.join(os.path.dirname(__file__), "output/final_performance/")


def clear_out_directory(directory, with_out_cargo_clean):
    if not with_out_cargo_clean:
        os.system("cargo clean")
    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            try:
                os.remove(file_path)
                print(f"Deleted file: {file_path}")
            except Exception as e:
                print(f"Error deleting file {file_path}: {e}")

if __name__ == '__main__':
    if len(sys.argv) > 1:
        clear_out_directory(OUT_DIR, True)
    else:
        clear_out_directory(OUT_DIR, False)

