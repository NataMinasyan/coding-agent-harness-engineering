Post URLs drop accented letters

A post titled "Café Olé" gets the URL `/2026/caf-ol/`. Accented letters are deleted instead of
being written without the accent:

```python
>>> from blog import Post, post_url
>>> post_url(Post("Café Olé", "..."), 2026)
'/2026/caf-ol/'
```

Expected `/2026/cafe-ole/`. Same for "Crème brûlée" (should be `creme-brulee`) and "Ñandú"
(`nandu`).
