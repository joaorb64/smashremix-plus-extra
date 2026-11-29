"""Read the real unittest inventory, including inherited test methods.

Discovery constructs cases but does not execute their tests or setup methods.
Callers own native/discovery-skip policy and expected character case sets.
"""
import unittest


def discover_cases(modules):
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromNames(list(modules))
    if loader.errors:
        raise ValueError('Unittest inventory import failed: ' + '\n'.join(loader.errors))
    output = {}

    def visit(node):
        if isinstance(node, unittest.TestSuite):
            for child in node:
                visit(child)
            return
        if not isinstance(node, unittest.TestCase):
            raise TypeError('Expected an actual unittest case, got ' + type(node).__name__)
        full = node.id()
        short = '.'.join(full.split('.')[-2:])
        if short in output:
            raise ValueError('Duplicate or ambiguous character case ID: ' + short)
        cls, method = type(node), node._testMethodName
        owner = next(base for base in cls.__mro__ if method in base.__dict__)
        function = getattr(cls, method)
        output[short] = dict(full_id=full, module=cls.__module__, class_name=cls.__name__,
            method_name=method, defining_class=owner.__module__ + '.' + owner.__name__,
            inherited=owner is not cls,
            class_skip=bool(getattr(cls, '__unittest_skip__', False)),
            class_skip_reason=getattr(cls, '__unittest_skip_why__', None),
            method_skip=bool(getattr(function, '__unittest_skip__', False)),
            method_skip_reason=getattr(function, '__unittest_skip_why__', None))

    visit(suite)
    return output
