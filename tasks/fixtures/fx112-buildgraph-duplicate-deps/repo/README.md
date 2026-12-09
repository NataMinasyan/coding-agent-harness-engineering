# buildgraph

Plan the order in which to build targets. Build file format, one rule per line:

    target: dep1 dep2      # target depends on dep1 and dep2
    @group: a b            # a named group; "@group" in a rule expands to its members
