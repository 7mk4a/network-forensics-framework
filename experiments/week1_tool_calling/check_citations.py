# check_citations.py
import re


def check_citations(answer, returned_ids):
    cited = set(re.findall(r"evt_[0-9]{6}", answer or ""))
    return {
        "cited": sorted(cited),
        "not_returned": sorted(cited - returned_ids),  # must be empty
        "has_citations": bool(cited),
    }
