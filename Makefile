.PHONY: help test test-python test-cpp demo validate format-check clean

BUILD_DIR ?= build

help:
	@echo "NEXUS development commands"
	@echo "  make test         Run Python and C++ test suites"
	@echo "  make test-python  Run Python unit and CLI tests"
	@echo "  make test-cpp     Configure, build and test the C++17 engine"
	@echo "  make demo         Run the sample reasoning workflow"
	@echo "  make validate     Validate the bundled knowledge base"

test: test-python test-cpp

test-python:
	python -m compileall -q nexus tests
	python -m unittest discover -s tests -v

test-cpp:
	cmake -S . -B $(BUILD_DIR) -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
	cmake --build $(BUILD_DIR) --config Release --parallel
	ctest --test-dir $(BUILD_DIR) --build-config Release --output-on-failure

demo:
	python -m nexus demo

validate:
	python -m nexus validate

format-check:
	python -m compileall -q nexus tests

clean:
	python -c "import shutil; shutil.rmtree('$(BUILD_DIR)', ignore_errors=True)"
