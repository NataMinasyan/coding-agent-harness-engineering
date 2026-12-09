from dataclasses import dataclass

from blog.slug import slugify


@dataclass
class Post:
    title: str
    body: str

    @property
    def slug(self) -> str:
        return slugify(self.title)

    @property
    def summary(self) -> str:
        first = self.body.strip().split("\n\n")[0]
        return first if len(first) <= 140 else first[:137].rstrip() + "..."
