from care.emr.models.tag_config import TagConfig


def normalise(name: str) -> str:
    return " ".join((name or "").split()).casefold()


def matching_tags(tag_ids, resource: str, names) -> list:
    """Tags of `resource` whose own name, or a parent's name, is in `names`."""
    watched = {normalise(name) for name in names}
    tags = list(TagConfig.objects.filter(id__in=tag_ids, resource=resource))
    parent_ids = {pid for tag in tags for pid in (tag.parent_cache or [])}
    parent_names = dict(TagConfig.objects.filter(id__in=parent_ids).values_list("id", "display"))
    return [
        tag
        for tag in tags
        if normalise(tag.display) in watched
        or any(normalise(parent_names.get(pid, "")) in watched for pid in tag.parent_cache or [])
    ]
