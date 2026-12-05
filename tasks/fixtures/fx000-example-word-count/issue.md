word_count() gives wrong numbers for normal text

I'm counting words in paragraphs copied from documents and the numbers are too high or too low:

```python
>>> from textstats import word_count
>>> word_count("hello  world")      # two spaces
3
>>> word_count("one\ntwo\tthree")
1
>>> word_count("wait ... what?")
3
```

I'd expect 2, 3 and 2. average_word_length() also looks off for text with double spaces.
