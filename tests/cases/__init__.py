def load_tests(loader, tests, pattern):
    # Discovery wrappers own collection. Windows matches Test*.py to test*.py.
    return tests
