from claude_swarm.names import NamePool

def test_name_pool_has_8_names():
    pool = NamePool()
    assert len(pool.available) == 8

def test_name_pool_assigns_unique():
    pool = NamePool()
    n1 = pool.take()
    n2 = pool.take()
    assert n1 != n2
    assert n1 not in pool.available

def test_name_pool_release():
    pool = NamePool()
    n1 = pool.take()
    pool.release(n1)
    assert n1 in pool.available

def test_name_pool_exhaustion():
    pool = NamePool()
    names = [pool.take() for _ in range(8)]
    assert len(set(names)) == 8
    assert pool.take() is None

def test_all_names_are_from_hackers():
    pool = NamePool()
    expected = {
        "Crash Override", "Acid Burn", "Cereal Killer", "Lord Nikon",
        "Phantom Phreak", "The Plague", "Razor", "Blade",
    }
    assert pool.available == expected
