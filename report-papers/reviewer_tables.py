#!/usr/bin/env python3
"""
reviewer_tables.py - Tái lập các bảng định lượng mà phản biện yêu cầu (SIEV-2026-051).

Đọc đầu ra của thí nghiệm cuối (experiments/paired_30) và tạo ra:
  T1_absolute_means.csv       Giá trị tuyệt đối (TB, SD) của từng chính sách x kịch bản   -> Bảng 5 của bản thảo
  T2_paired_effects.csv       Chênh lệch ghép cặp B6 - đối chứng: TB, KTC bootstrap 95%,
                              dz, p Wilcoxon, p t ghép cặp, p hiệu chỉnh Holm             -> Bảng 6, 7
  T3_common_served.csv        Thời gian đáp ứng chỉ tính trên các ca cả hai chính sách
                              đều phục vụ (loại hiệu ứng chọn mẫu)                         -> Bảng 7
  T4_break_even.csv           Ngưỡng hòa vốn của việc đánh đổi tốc độ - khả năng phục vụ    -> Mục 3.4

Cách chạy (từ thư mục gốc của repo):
  python reviewer_tables.py --exp experiments/paired_30 --out report_exports/reviewer_tables

Quy ước: delta = B6 - đối chứng.  Với chỉ tiêu "càng thấp càng tốt" (thời gian) delta < 0 là B6 tốt hơn;
với chỉ tiêu "càng cao càng tốt" (tỷ lệ) delta > 0 là B6 tốt hơn.
Bootstrap giữ nguyên cấu hình của analyze_paired.py: bách phân vị, 5000 lần lấy mẫu lại, seed 20260929,
đơn vị lấy mẫu là cặp (kịch bản, lần lặp).
"""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

SEED, NBOOT = 20260929, 5000
SCEN = ["normal", "peak", "high_demand"]
COMPARATORS = ["B3", "B4"]
METRICS = {  # tên cột -> (nhãn, hệ số nhân, hướng tốt: -1 thấp hơn là tốt, +1 cao hơn là tốt)
    "avg_response_time_min": ("Thời gian đáp ứng TB (phút)", 1.0, -1),
    "feasible_rate_overall": ("Tỷ lệ phục vụ khả thi (%)", 100.0, +1),
    "SLA_pass_rate": ("Tỷ lệ đạt SLA (%)", 100.0, +1),
    "time_to_compatible_hospital": ("Thời gian tới bệnh viện phù hợp (phút)", 1.0, -1),
    "P95_response_P1": ("P95 thời gian đáp ứng ca P1 (phút)", 1.0, -1),
    "unserved_count": ("Số ca không được phục vụ / 100 ca", 1.0, -1),
    "feasible_rate_P1": ("Tỷ lệ phục vụ khả thi ca P1 (%)", 100.0, +1),
    "feasible_rate_P2": ("Tỷ lệ phục vụ khả thi ca P2 (%)", 100.0, +1),
    "feasible_rate_P3": ("Tỷ lệ phục vụ khả thi ca P3 (%)", 100.0, +1),
    "feasible_rate_P4": ("Tỷ lệ phục vụ khả thi ca P4 (%)", 100.0, +1),
    "charged_after_mission_count": ("Số lần sạc sau nhiệm vụ / ngày (chẩn đoán cơ chế)", 1.0, 0),
    "b6_epsilon_relaxation_count": ("Số lần nới ràng buộc ε của B6 (chỉ có ý nghĩa với B6)", 1.0, 0),
}
PRIMARY = ["avg_response_time_min", "feasible_rate_overall"]  # họ kiểm định chính (Holm)


def boot_ci(x: np.ndarray):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    rng = np.random.default_rng(SEED)
    m = x[rng.integers(0, len(x), size=(NBOOT, len(x)))].mean(axis=1)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))


def holm(p: pd.Series) -> pd.Series:
    order = p.sort_values().index
    m, out, run = len(p), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * p[k]))
        out[k] = run
    return pd.Series(out)


def paired_row(d: np.ndarray) -> dict:
    d = np.asarray(d, float); d = d[np.isfinite(d)]
    lo, hi = boot_ci(d)
    sd = d.std(ddof=1) if len(d) > 1 else np.nan
    try:
        pw = stats.wilcoxon(d, zero_method="wilcox", method="auto").pvalue if np.any(d != 0) else 1.0
    except ValueError:
        pw = np.nan
    pt = stats.ttest_1samp(d, 0.0).pvalue if len(d) > 1 and sd > 0 else np.nan
    sh = stats.shapiro(d).pvalue if len(d) >= 3 and sd > 0 else np.nan
    return dict(n=len(d), mean=d.mean(), ci_low=lo, ci_high=hi, dz=d.mean() / sd if sd > 0 else np.nan,
                p_wilcoxon=pw, p_ttest=pt, p_shapiro_diff=sh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", default="experiments/paired_30")
    ap.add_argument("--out", default="report_exports/reviewer_tables")
    a = ap.parse_args()
    exp, out = Path(a.exp), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(exp / "replication_metrics.csv")
    if "routing_source" in df and (df.routing_source != "osmnx").any():
        print("CẢNH BÁO: có dòng không dùng định tuyến OSMnx - KHÔNG dùng làm bằng chứng cuối.")

    # ---- T1: giá trị tuyệt đối
    rows = []
    for (s, p), g in df.groupby(["scenario_id", "policy_id"]):
        r = dict(scenario=s, policy=p, n=len(g))
        for m, (lab, k, _) in METRICS.items():
            if m in g:
                r[f"{m}_mean"], r[f"{m}_sd"] = g[m].mean() * k, g[m].std(ddof=1) * k
        rows.append(r)
    pd.DataFrame(rows).to_csv(out / "T1_absolute_means.csv", index=False, float_format="%.4f")

    # ---- T2: hiệu ứng ghép cặp
    rows = []
    for s in SCEN:
        w = df[df.scenario_id == s].pivot(index="replication_id", columns="policy_id")
        for c in COMPARATORS:
            for m, (lab, k, sign) in METRICS.items():
                if (m, "B6") not in w or (m, c) not in w:
                    continue
                d = (w[(m, "B6")] - w[(m, c)]).to_numpy() * k
                rows.append(dict(scenario=s, comparator=c, metric=m, label=lab, direction_good=sign,
                                 **paired_row(d)))
    t2 = pd.DataFrame(rows)
    for fam, mask in {"primary": t2.metric.isin(PRIMARY), "secondary": ~t2.metric.isin(PRIMARY)}.items():
        sub = t2[mask]
        t2.loc[mask, "family"] = fam
        t2.loc[mask, "p_wilcoxon_holm"] = holm(sub.p_wilcoxon.fillna(1.0)).reindex(sub.index).values
        t2.loc[mask, "p_ttest_holm"] = holm(sub.p_ttest.fillna(1.0)).reindex(sub.index).values
    t2.to_csv(out / "T2_paired_effects.csv", index=False, float_format="%.5f")

    # ---- T3: thời gian đáp ứng trên tập ca cùng được phục vụ
    rows = []
    for s in SCEN:
        for c in COMPARATORS:
            diffs, shared = [], []
            for rep in sorted(df[df.scenario_id == s].replication_id.unique()):
                try:
                    m6 = pd.read_csv(exp / "runs" / s / rep / "B6" / "mission_metrics.csv.gz")
                    mc = pd.read_csv(exp / "runs" / s / rep / c / "mission_metrics.csv.gz")
                except FileNotFoundError:
                    continue
                j = m6.merge(mc, on="incident_id", suffixes=("_6", "_c"))
                j = j[(j.served_6 == 1) & (j.served_c == 1)]
                if j.empty:
                    continue
                diffs.append(j.response_time_min_6.mean() - j.response_time_min_c.mean()); shared.append(len(j))
            if diffs:
                rows.append(dict(scenario=s, comparator=c, mean_shared_incidents=np.mean(shared),
                                 **paired_row(np.array(diffs))))
    pd.DataFrame(rows).to_csv(out / "T3_common_served.csv", index=False, float_format="%.5f")

    # ---- T4: ngưỡng hòa vốn  tau* = delta_t * S / delta_U   (S: số ca được phục vụ, U: số ca không được phục vụ thêm)
    rows = []
    for s in SCEN:
        w = df[df.scenario_id == s].pivot(index="replication_id", columns="policy_id")
        for c in COMPARATORS:
            dt = (w[("avg_response_time_min", "B6")] - w[("avg_response_time_min", c)]).mean()
            dU = (w[("unserved_count", "B6")] - w[("unserved_count", c)]).mean()
            S = w[("served_count", c)].mean()
            rows.append(dict(scenario=s, comparator=c, delta_t_min=dt, extra_unserved_per_100=dU, served_comparator=S,
                             tau_break_even_min=(-dt * S / dU) if (dU > 0 and dt < 0) else np.nan))
    pd.DataFrame(rows).to_csv(out / "T4_break_even.csv", index=False, float_format="%.4f")
    print("Đã ghi 4 bảng vào", out)


if __name__ == "__main__":
    main()
