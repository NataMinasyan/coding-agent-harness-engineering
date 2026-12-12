### edit: change a file safely (instead of sed)
Replace exact text. SEARCH must match the file exactly once (indentation included):

```mswea_bash_command
edit path/to/file.py <<'EOF'
<<<<<<< SEARCH
    return a - b
=======
    return a + b
>>>>>>> REPLACE
EOF
```

Several blocks can follow each other. If any block fails, or the edit would make a Python file invalid, nothing changes and the error says why. `edit NEW_FILE --create <<'EOF' ... EOF` makes a new file.