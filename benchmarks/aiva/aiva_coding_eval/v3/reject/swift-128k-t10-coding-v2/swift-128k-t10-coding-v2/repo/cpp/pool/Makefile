CXX ?= g++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -O1 -g -fsanitize=address,undefined

test: test_pool.cpp pool.cpp pool.h
	$(CXX) $(CXXFLAGS) -o test_pool test_pool.cpp pool.cpp
	./test_pool

.PHONY: test
