from blog.post import Post
from blog.slug import slugify


def post_url(post: Post, year: int) -> str:
    return f"/{year}/{post.slug}/"


def unique_slug(title: str, taken: set[str]) -> str:
    base = slugify(title)
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    return slug
