# Decisions

Decisions about the shared server are in the `infra` repository.

## Pin exact versions of our direct dependencies
- **Chose:** exact versions in `pyproject.toml`, installed with pip.
- **Rejected:** open ranges such as `fastapi>=0.170`, because a new release could break a build we didn't change. Also a lock-file tool such as uv, because it is one more thing to learn.
- **Limit:** the packages that our dependencies pull in are not pinned.
