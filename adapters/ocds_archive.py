"""Read one retained OCDS compiled release exported by the operator from a public archive."""

from hashlib import sha256
import json

from adapters.submission_status import SubmissionStatusError


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field.")
    return result


def pinned_release(directory, digest, limit):
    path = (directory / f"{digest}.json").resolve()
    if path.parent != directory or not path.is_file():
        raise SubmissionStatusError("The selected procurement record is unavailable.")
    try:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit or sha256(raw).hexdigest() != digest:
            raise ValueError
        release = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
        if not isinstance(release, dict):
            raise ValueError
        return release
    except (ValueError, OSError, RecursionError, OverflowError):
        raise SubmissionStatusError("The selected procurement record differs from the pinned JSON original.") from None
