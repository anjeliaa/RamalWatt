import numpy as np
import pandas as pd

from src.features import build_dataset, chronological_split, time_features


def fake_df(n=400, seed=0):
    rng = np.random.RandomState(seed)
    idx = pd.date_range("2016-01-11 17:00", periods=n, freq="10min")
    return pd.DataFrame({
        "Appliances": rng.randint(10, 500, n).astype(float), "lights": rng.randint(0, 40, n).astype(float),
        "T2": rng.uniform(17, 25, n), "RH_2": rng.uniform(30, 50, n),
        "T_out": rng.uniform(-3, 15, n), "RH_out": rng.uniform(40, 100, n),
    }, index=idx)


def test_target_is_sum_of_next_hour():
    df = fake_df()
    ds = build_dataset(df)
    t = ds.index[10]
    pos = df.index.get_loc(t)
    assert ds.loc[t, "target"] == df["Appliances"].iloc[pos + 1:pos + 7].sum()


def test_features_do_not_use_future():
    df = fake_df()
    ds1 = build_dataset(df)
    t = ds1.index[50]
    df2 = df.copy()
    df2.loc[df2.index > t, ["Appliances", "lights"]] = 9999.0   # ubah masa depan
    ds2 = build_dataset(df2)
    cols = [c for c in ds1.columns if c not in ("target",)]
    pd.testing.assert_series_equal(ds1.loc[t, cols], ds2.loc[t, cols])


def test_rolling_windows():
    df = fake_df()
    ds = build_dataset(df)
    t = ds.index[20]
    pos = df.index.get_loc(t)
    assert np.isclose(ds.loc[t, "app_mean_1h"], df["Appliances"].iloc[pos - 5:pos + 1].mean())
    assert np.isclose(ds.loc[t, "app_mean_24h"], df["Appliances"].iloc[pos - 143:pos + 1].mean())


def test_split_is_chronological_with_gap():
    tr, va, te = chronological_split(1000)
    assert tr.max() < va.min() < va.max() < te.min()
    assert va.min() - tr.max() > 6 and te.min() - va.max() > 6
    assert len(set(tr) & set(va)) == 0 and len(set(va) & set(te)) == 0


def test_time_features_cyclic_and_weekend():
    s, c, wk = time_features(np.array([0.0, 24.0]), np.array([4, 5]))
    assert np.isclose(s[0], s[1]) and np.isclose(c[0], c[1])
    assert list(wk) == [0, 1]
