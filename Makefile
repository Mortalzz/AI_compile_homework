.PHONY: test-all test-data test-s test-t test-compare test-regression benchmark report progress full
test-all test-data test-s test-t test-compare test-regression benchmark report progress full:
	$(MAKE) -C sysycompiler $@
