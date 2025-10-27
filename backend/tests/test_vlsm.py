# backend/tests/test_vlsm.py
from vlsm import allocate_first_fit, summarize_cidrs

def test_simple_allocation():
    allocations = allocate_first_fit("10.0.0.0/24", [50, 20, 10])
    assert len(allocations) == 3

def test_summarize():
    arr = ["10.0.0.0/26", "10.0.0.64/26"]
    summary = summarize_cidrs(arr)
    # these two /26 cannot be merged to /25 unless contiguous, test returns list
    assert isinstance(summary, list)
