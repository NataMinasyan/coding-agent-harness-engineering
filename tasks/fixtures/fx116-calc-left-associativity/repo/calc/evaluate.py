from calc.parser import Parser
from calc.tokens import tokenize


def evaluate(text):
    """Evaluate an arithmetic expression and return a number."""
    return Parser(tokenize(text)).parse()
