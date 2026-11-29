all: puzzle_core

puzzle_core: puzzle_core.cpp
	g++ -O2 -std=c++17 -o puzzle_core puzzle_core.cpp

clean:
	rm -f puzzle_core
