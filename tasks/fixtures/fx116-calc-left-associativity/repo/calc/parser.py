class Parser:
    """Recursive-descent parser that evaluates as it goes."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def take(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def parse(self):
        value = self.expr()
        if self.peek() is not None:
            raise ValueError("unexpected trailing tokens")
        return value

    def expr(self):
        left = self.term()
        tok = self.peek()
        if tok in (("op", "+"), ("op", "-")):
            self.take()
            right = self.expr()
            return left + right if tok[1] == "+" else left - right
        return left

    def term(self):
        left = self.factor()
        while self.peek() in (("op", "*"), ("op", "/")):
            op = self.take()[1]
            right = self.factor()
            left = left * right if op == "*" else left / right
        return left

    def factor(self):
        tok = self.peek()
        if tok is None:
            raise ValueError("unexpected end of input")
        self.take()
        if tok[0] == "num":
            return tok[1]
        if tok == ("op", "("):
            value = self.expr()
            if self.peek() != ("op", ")"):
                raise ValueError("missing )")
            self.take()
            return value
        if tok == ("op", "-"):
            return -self.factor()
        raise ValueError(f"unexpected token {tok}")
