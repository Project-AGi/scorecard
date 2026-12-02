CXX ?= g++
CXXFLAGS ?= -std=c++17 -Wall -Wextra -O1

test: test_stats.cpp stats.cpp stats.h
	$(CXX) $(CXXFLAGS) -o test_stats test_stats.cpp stats.cpp
	./test_stats

.PHONY: test
