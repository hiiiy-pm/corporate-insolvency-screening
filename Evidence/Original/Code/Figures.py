"""Graphics for Exception budgets and reassignment in fixed-capacity corporate insolvency screening.

Yongye Huang and Zhining Wang

Run python Figures.py --output plots from the directory containing this file.
Choose a new or empty folder. The data are read from ../Data or the code
folder. Section S10 of the online appendix links the figures to their inputs.
This renderer requires no linked records, training or optimization. Figure 1
is schematic. S1 uses stored shares of optimal lists. Other panels use the
reported results and annotated reference values.
The original typesetting uses Arial. A substitute font may change text widths.
"""

import argparse
from functools import lru_cache
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, FancyArrowPatch

from Screening import load_data


@lru_cache(maxsize=None)
def sheet(name):
    """Read one labelled dataset without altering the stored records."""
    section = evidence["datasets"][name]
    data = pd.DataFrame.from_records(section["records"], columns=section["fields"])
    if "Date" in data:
        data["Date"] = data["Date"].astype(str)
    return data


def save(fig, idx):
    path = destination / f"Figure_{idx}.pdf"
    fig.savefig(
        path,
        metadata={
            "Title": "Figure " + str(idx),
            "Author": "Yongye Huang and Zhining Wang",
            "Creator": "Matplotlib",
            "CreationDate": None,
        },
    )
    plt.close(fig)
    print(path.name)


I = "#142F43"
T = "#00796F"
B = "#315E91"
R = "#A84617"
K = "#4A5965"
H = "#8C5816"
L = "#D3DFE2"
SL = "#EEF3F5"
TL = "#DCF1EB"
RL = "#F7EAE2"
mpl.rcParams.update(
    {
        "font.family": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "font.size": 8.5,
        "text.color": I,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.spines.bottom": False,
        "axes.labelcolor": I,
        "axes.titlecolor": I,
        "axes.linewidth": 0.55,
        "xtick.color": K,
        "ytick.color": K,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "xtick.major.pad": 3,
        "ytick.major.pad": 3,
        "axes.unicode_minus": True,
        "axes.axisbelow": True,
        "lines.solid_capstyle": "round",
        "hatch.linewidth": 0.48,
    }
)


def paper(height):
    return plt.figure(figsize=(460 / 72, height / 72), facecolor="white")


def txt(ax, x, y, s, ha="center", c=I, weight="normal", size=8.5, **kwargs):
    return ax.text(x, y, s, ha=ha, va="center", color=c, fontweight=weight, fontsize=size, **kwargs)


def top(fig, x, y, s, col=I, sz=9.3, weight="bold", **kw):
    fig.text(x, y, s, fontsize=sz, fontweight=weight, color=col, va="center", **kw)


def display(h):
    fig = paper(h)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 460), ylim=(h, 0))
    ax.axis("off")
    return fig, ax


def seg(a, x, y, z, w, c=L, l=0.75, **kw):
    a.plot([x, z], [y, w], c=c, lw=l, **kw)


def label(a, x, y, s, c=I):
    txt(a, x, y, s, "left", c, "bold", 9.4)


def arrow(ax, p, q, col=K, ms=7, **kw):
    ax.add_patch(
        FancyArrowPatch(
            p,
            q,
            arrowstyle="-|>",
            mutation_scale=ms,
            color=col,
            lw=0.82,
            shrinkA=0,
            shrinkB=0,
            **kw,
        )
    )


def figure_1():
    """Quota branches for an initially full schedule."""
    fig = paper(124)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 460)
    ax.set_ylim(0, 124)
    ax.axis("off")
    for x, z in [
        (8, "Review seats"),
        (101, "Initial schedule"),
        (237, "Position relative to the grade"),
        (403, "List count"),
    ]:
        txt(ax, x, 115, z, "left", weight="bold", size=8.4)
    ax.plot([7, 454], [106, 106], color=I, lw=0.65)
    ax.plot([72, 72], [26, 80], color=I, lw=1.0)
    ax.plot([37, 72], [53, 53], color=I, lw=1.0)
    ax.scatter(27, 53, s=405, facecolor=I, edgecolor=I, zorder=4)
    txt(ax, 27, 53, "K", c="white", weight="bold", size=10, zorder=6)
    for yc, title, rule, col in [(80, "Kept", "at least K − r", B), (26, "Added", "at most r", T)]:
        arrow(ax, (72, yc), (94, yc), col, 6)
        txt(ax, 102, yc + 5, title, "left", col, "bold", 9.4)
        txt(ax, 102, yc - 6, rule, "left", K, size=8.1)
        ax.plot([164, 201, 201], [yc, yc, yc + 11], c=col, lw=0.9)
        ax.plot([201, 201], [yc, yc - 11], c=col, lw=0.9)
        for t1 in [-11, 11]:
            arrow(ax, (201, yc + t1), (225, yc + t1), col, 6)
    for yc, title, rule, col, fill in [
        (91, "Above the cutoff grade", "≥ A − d", B, SL),
        (69, "In grade, scheduled", "free", B, "white"),
        (37, "In grade, unscheduled", "free", T, "white"),
        (15, "Below the cutoff grade", "≤ d", T, TL),
    ]:
        ax.add_patch(Rectangle((232, yc - 8), 221, 16, fc=fill, ec="none"))
        ax.plot([232, 232], [yc - 7, yc + 7], color=col, lw=1.45)
        txt(ax, 239, yc, title, "left", I, size=8.5)
        txt(
            ax,
            427,
            yc,
            rule,
            c=col if rule != "free" else K,
            weight="bold" if rule != "free" else "normal",
        )
    save(fig, 1)


def figure_2():
    """Decomposition of displacements and gains."""
    fig = paper(182)
    ax = fig.add_axes([0.014, 0.02, 0.98, 0.94])
    ax.axis("off")
    z = sheet("Rankings").query("design=='Raw'")
    ax.set_xlim(-62, 105)
    ax.set_ylim(-1, 6.65)
    for a in [-40, -20, 0, 20, 40, 60]:
        ax.plot([a, a], [-0.36, 5.42], lw=0.55 if a else 0.85, c=L if a else K, zorder=0)
        txt(ax, a, -0.69, str(abs(a)), c=K, size=8)
    txt(ax, -60, 6.05, "Group", "left", weight="bold")
    txt(ax, -21, 6.05, "Displaced", c=R, weight="bold")
    txt(ax, 3.8, 6.05, "Pass test", "left", weight="bold", c=B)
    txt(ax, 44, 6.05, "Fail odds test", weight="bold", c=T)
    txt(ax, 84, 6.05, "Gained", weight="bold")
    txt(ax, 100, 6.05, "Net", weight="bold")
    ax.plot([-60, 104], [5.62, 5.62], lw=0.6, c=I)
    ax.plot([77, 77], [-0.35, 5.61], lw=0.65, c=L)
    for j, v in enumerate(z.itertuples()):
        y = 5 - j
        txt(ax, -60, y, v.sample, "left", weight="bold")
        ax.barh(y, -v.lost, 0.48, color=R)
        txt(ax, -v.lost - 1.5, y, str(v.lost), "right", c=R)
        ax.barh(y, v.ready, 0.48, color=B)
        ax.barh(
            y,
            v.entered_excluded,
            0.48,
            left=v.ready,
            facecolor=TL,
            edgecolor=T,
            hatch="//////",
            lw=0.6,
        )
        ax.scatter(v.ready, y, s=18, marker="|", lw=1, color=I, zorder=3)
        txt(
            ax,
            v.ready + v.entered_excluded * 0.5,
            y,
            str(int(v.entered_excluded)),
            c=T,
            weight="bold",
            size=8.0,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.55),
        )
        txt(ax, 84, y, str(v.gained), weight="bold")
        txt(ax, 100, y, f"{v.net:+d}".replace("-", "−"), c=R if v.net < 0 else I, weight="bold")
    save(fig, 2)


def figure_3():
    """Budget comparisons on a common scale."""
    z = sheet("Rankings").query("design=='Budget'")
    fig = paper(241)
    keys = ["V", "W", "VF", "N", "NL", "Y"]
    x = np.array([0, 1, 5, 10, 20])
    for j, k in enumerate(keys):
        a = fig.add_axes([0.081 + 0.313 * (j % 3), 0.556 - 0.374 * (j // 3), 0.266, 0.282])
        a.set_xlim(-0.9, 21)
        a.set_ylim(-6.5, 27)
        v = z[z["sample"].eq(k)].set_index("method")
        p = v.loc[["Joint" + str(t) for t in x], "net"].values
        q = v.loc[["Simple" + str(t) for t in x], "net"].values
        a.set_yticks([-5, 0, 10, 20])
        a.grid(axis="y", lw=0.48, color=L)
        a.axhline(0, lw=0.68, c=K)
        a.axvspan(9.25, 10.75, color=SL)
        a.plot(x, p, marker="o", ms=3.9, mew=1, mfc="white", color=T, lw=1.25, zorder=3)
        a.plot(x, q, marker="x", ms=4.1, mew=1.1, color=R, lw=0.9, dashes=(3, 2.1), zorder=4)
        a.set_xticks([0, 5, 10, 15, 20])
        if j % 3:
            a.set_yticklabels([])
        if j < 3:
            a.set_xticklabels([])
        a.text(0.023, 0.936, k, va="top", transform=a.transAxes, weight="bold", fontsize=9.5)
        a.tick_params(labelsize=8.1)
    fig.text(
        0.017, 0.518, "Net openings detected", rotation=90, ha="center", va="center", fontsize=8.6
    )
    top(
        fig,
        0.52,
        0.039,
        "Permitted exceptions (% of review seats)",
        sz=8.5,
        weight="normal",
        ha="center",
    )
    fig.legend(
        [
            Line2D([0], [0], c=T, marker="o", ms=4, mfc="white", lw=1.25),
            Line2D([0], [0], c=R, dashes=(3, 2), marker="x", ms=4, lw=1),
            Rectangle((0, 0), 1, 1, fc=SL, ec=L),
        ],
        ["Joint selection", "Direct repair", "10% reference"],
        loc="upper center",
        bbox_to_anchor=(0.52, 1.006),
        ncol=3,
        frameon=False,
        fontsize=8.6,
    )
    save(fig, 3)


def figure_4():
    """Certified frontier and bill differences."""
    fig = paper(194)
    v = sheet("Envelope")
    a = fig.add_axes([0.083, 0.195, 0.386, 0.644])
    b = fig.add_axes([0.578, 0.195, 0.39, 0.644])
    top(fig, 0.022, 0.938, "a   Resource frontier in Y")
    top(fig, 0.51, 0.938, "b   When 807 approvals are optimal")
    u = v.dropna(subset=["plot_moves"])
    a.set_xlim(763, 873)
    a.set_ylim(998, 1172)
    a.grid(axis="y", color=L, lw=0.52)
    a.set_xticks([768, 793, 818, 843, 868])
    a.set_yticks([1000, 1050, 1100, 1150])
    a.yaxis.set_major_formatter(lambda x, pos: f"{x:,.0f}")
    a.plot(u.approval_cap, u.plot_moves, lw=1.2, c=I, marker="o", ms=3.5, mfc="white", mew=0.85)
    a.scatter([768, 818], [1161, 1039], c=T, s=22, zorder=4)
    a.plot([768, 818, 818], [1161, 1161, 1039], lw=0.8, ls=(0, (2, 2)), c=T)
    txt(a, 793, 1148, "+50", c=T, weight="bold")
    txt(a, 820, 1101, "−122 moves", "left", c=T, weight="bold")
    a.set_xlabel("Approval limit")
    a.set_ylabel("Minimum moves", labelpad=1.8)
    b.set_xlim(0.88, 1.37)
    b.set_ylim(-0.53, 1.76)
    b.set_yticks([-0.5, 0, 0.5, 1, 1.5])
    b.set_xticks([0.9, 1.0, 1.1, 1.25, 1.35])
    b.xaxis.set_major_formatter(lambda x, pos: f"{x:.2f}")
    b.axvspan(1, 1.25, color=TL)
    b.grid(axis="y", color=L, lw=0.5)
    b.set_ylabel("Extra cost in move units", labelpad=1)
    b.set_xlabel("Approval price / move price")
    for j, col, dash, p0 in [
        (803, T, "-", (0.938, 1.49)),
        (805, R, (0, (4, 2)), (1.16, 0.885)),
        (807, I, "-", (0.94, -0.19)),
        (808, B, (0, (1.5, 1.7)), (1.324, 0.14)),
    ]:
        d = float(v[v.approval_cap.eq(j)].lower_moves.iloc[0]) - 1049
        x = np.array([0.88, 1.37])
        b.plot(x, d + (j - 807) * x, color=col, ls=dash, lw=1.38 if j == 807 else 1.22)
        txt(b, *p0, str(j), c=col, weight="bold", size=8.15)
    b.scatter([1, 1.25], [0, 0], s=17, c=I, zorder=6)
    for ax in [a, b]:
        ax.tick_params(labelsize=8)
        ax.spines["bottom"].set_visible(True)
        ax.spines["bottom"].set_color(L)
    save(fig, 4)


def figure_5():
    """Unrestricted and order-constrained reach."""
    a = sheet("Room").set_index("moves").rename(columns={"hits_low": "min", "hits_high": "max"})
    b = sheet("Order").set_index("Moves").reindex(a.index)
    f = paper(188)
    top(f, 0.012, 0.956, "A   Reach of 34 additional moves", sz=9.7)
    top(f, 0.668, 0.956, "B   The first two moves", sz=9.7)
    ax = f.add_axes([0.064, 0.191, 0.49, 0.65])
    x = a.index.to_numpy() - 2317
    hi = a["max"].to_numpy()
    ord = b.Upper.to_numpy()
    ax.set_xlim(-0.35, 35)
    ax.set_ylim(89.3, 106.4)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 30, 34])
    ax.set_yticks([92, 94, 98, 102, 105])
    ax.grid(axis="y", color=L, lw=0.5)
    ax.fill_between(x, ord, hi, step="post", color=SL, lw=0)
    ax.step(x, hi, where="post", color=I, lw=1.4)
    ax.step(x, ord, where="post", color=T, lw=1.65)
    ax.plot([0, 34], [92, 92], dashes=(2, 2.5), color=K, lw=0.65)
    for n, mark, cap, align, dy in [
        (0, "o", "Minimum", "left", -1.74),
        (27, "D", "Net", "center", -1.74),
        (34, "s", "Greedy", "center", -1.74),
    ]:
        ax.scatter(n, 92, marker=mark, color=R, ec="white", s=27, lw=0.7, zorder=8, clip_on=False)
        txt(ax, n, 92 + dy, cap, ha=align, c=R, size=8)
    txt(ax, 11.4, 103.6, "Unrestricted", weight="bold", size=8.35)
    txt(ax, 22.5, 95.7, "Common order", weight="bold", size=8.35, c=T)
    for y, col in [(105, I), (94, T)]:
        ax.scatter(34, y, fc=col, s=15, lw=0)
        txt(ax, 35.3, y, str(y), ha="left", weight="bold", c=col)
    top(f, 0.062, 0.043, "Additional moves above 2,317", sz=8.4, weight="normal", col=K)
    ax = f.add_axes([0.701, 0.191, 0.26, 0.65])
    ax.set_ylim(87.55, 95.0)
    ax.set_xlim(-0.38, 2.38)
    ax.set_xticks([0, 1, 2])
    ax.set_yticks([88, 90, 92, 93, 94])
    ax.grid(axis="y", color=L, lw=0.5)
    for m in range(3):
        low = a["min"].iat[m]
        high = a["max"].iat[m]
        ax.plot([m, m], [low, high], lw=1.25, color=I)
        ax.scatter([m], [high], ec=I, fc="white", s=40, lw=1.1, zorder=6)
        if m > 0:
            ax.scatter([m], [low], ec=I, fc="white", s=27, lw=1.1, zorder=6)

        ax.scatter([m], [ord[m]], marker="s", s=25, fc=T, lw=0, zorder=7)
    ax.step([0, 1, 2], ord[:3], where="post", lw=1.4, color=T)
    txt(ax, 0.55, 94.1, "Upper limit", size=8.1, weight="bold")
    arrow(ax, (0.72, 93.82), (0.94, 93.24), col=I, ms=5)
    txt(ax, 0.10, 91, "Order", c=T, size=8.2, weight="bold")
    top(f, 0.7, 0.043, "Additional moves", sz=8.4, weight="normal", col=K)
    f.add_artist(Line2D([0.643, 0.643], [0.05, 0.975], color=L, lw=0.72))
    save(f, 5)


def figure_6():
    """Events that distinguish the five decisions in Late."""
    df = sheet("Differences")
    df = df[df.Sample == "Late"].reset_index(drop=True)
    compare = sheet("Increment").query("Sample=='Late'").groupby("Plan")[["Moves", "Hits"]].sum()
    fig, ax = display(173)
    pos = [124, 168, 212, 256, 300, 344, 388]
    for i, j, x in [
        (0, 0, "Apr ’20"),
        (1, 1, "Apr ’23"),
        (2, 2, "Oct ’22"),
        (3, 6, "October 2024"),
    ]:
        txt(ax, (pos[i] + pos[j]) / 2, 8, x, c=K, weight="bold")
        ax.plot([pos[i] - 17, pos[j] + 17], [17] * 2, color=K, lw=0.65)
    txt(ax, 1, 8, "Rule", "left", weight="bold")
    txt(ax, 92, 8, "Moves", "right", weight="bold")
    txt(ax, 457, 8, "Hits", "right", weight="bold")
    for x, lab in zip(pos, "ABCD" + "EFG"):
        txt(ax, x, 26, lab, c=K)
    ax.add_patch(Rectangle((0, 118.5), 460, 19, fc=TL, ec="none"))
    for h, label in enumerate(["Minimum", "Net", "Hold", "Restore", "Learn"]):
        y = 44 + h * 21
        txt(ax, 1, y, label, "left", weight="bold" if h == 4 else "normal")
        txt(ax, 92, y, f"{compare.loc[label, 'Moves']:,}", "right")
        txt(ax, 457, y, str(compare.loc[label, "Hits"]), "right", weight="bold")
        for n, x in enumerate(pos):
            a = df.loc[n, label]
            if a:
                ax.scatter(
                    x, y, s=67, marker="o", facecolor=T if h == 4 else I, linewidth=0, zorder=3
                )
            else:
                ax.plot([x - 3, x + 3], [y - 3, y + 3], lw=1.25, c=R)
                ax.plot([x - 3, x + 3], [y + 3, y - 3], lw=1.25, c=R)
    for h, n in [(1, 3), (2, 5), (3, 4)]:
        ax.add_patch(Rectangle((pos[n] - 9, 44 + h * 21 - 7.7), 18, 15.4, ec=R, fc="none", lw=0.8))
    ax.plot([0, 459], [143] * 2, color=L, lw=0.7)
    ax.scatter(5, 158, s=45, marker="o", facecolor=I, linewidth=0)
    txt(ax, 15, 158, "Detected", "left")
    for dy in [-3, 3]:
        ax.plot([78, 84], [158 + dy, 158 - dy], color=R, lw=1.25)
    txt(ax, 90, 158, "Missed", "left")
    ax.add_patch(Rectangle((147, 152), 14, 12, ec=R, fc="none", lw=0.8))
    txt(ax, 168, 158, "Only detection difference from Learn", "left")
    txt(ax, 457, 158, "90 common hits", "right", weight="bold", c=T)
    assert (
        compare.loc[["Minimum", "Net", "Hold", "Restore", "Learn"], "Hits"]
        - df[["Minimum", "Net", "Hold", "Restore", "Learn"]].sum()
        == 90
    ).all()
    save(fig, 6)


def figure_7():
    """Pairwise leads aggregated by sign."""
    z = sheet("Leads").query(
        'Sample in ["Legacy","Seasoned"] and Plan=="Notice" and Reference=="Learn"'
    )
    z = z.loc[z.index.repeat(z.Count)].copy()
    assert len(z) == 23
    fig, ax = display(209)
    start = 75
    end = 350

    def x(k):
        return start + k * (end - start) / 183

    txt(ax, 1, 7, "A    Openings unique to each list", ha="left", weight="bold", size=9.4)
    for j, label, col, mark in [(190, "Notice only", T, "o"), (267, "Learn only", R, "v")]:
        ax.scatter([j], [7], s=26, c=col, marker=mark)
        txt(ax, j + 9, 7, label, ha="left", c=col)
    txt(ax, 410, 7, "After day 30", weight="bold", size=8.2)
    ax.add_patch(Rectangle((x(0), 19), x(30) - x(0), 153, color=SL, lw=0))
    for k in range(0, 181, 30):
        ax.plot(
            [x(k)] * 2,
            [19, 172],
            color=K if k == 30 else L,
            lw=0.8 if k == 30 else 0.52,
            ls=(0, (3, 2)) if k == 30 else "-",
        )
        txt(ax, x(k), 182, str(k), c=K)
    for i, tag in enumerate(["Legacy", "Seasoned"]):
        y = 35 + i * 33
        txt(ax, 1, y, tag, ha="left", weight="bold")
        ax.plot([start, end], [y, y], color=L, lw=0.7)
        t = z[z.Sample.eq(tag)]
        for sign, col, m in [(1, T, "o"), (-1, R, "v")]:
            last = -500
            days = sorted(t[t.Sign.eq(sign)].Days)
            for j, d in enumerate(days):
                u = x(d)
                v = y - sign * (11 if u - last < 6 else 4)
                ax.plot([u, u], [y, v], c=col, lw=0.55)
                ax.scatter(
                    [u], [v], s=21, marker=m, color=col, zorder=4, edgecolor="white", linewidth=0.32
                )
                if u - last >= 6:
                    last = u
                else:
                    last = -500
        g = (t.Days.gt(30) & t.Sign.eq(1)).sum()
        l = (t.Days.gt(30) & t.Sign.eq(-1)).sum()
        txt(ax, 369, y, "+" + str(g), c=T, weight="bold", size=9)
        txt(ax, 397, y, "−" + str(l), c=R, weight="bold", size=9)
        txt(ax, 438, y, "=  +" + str(g - l), weight="bold", size=9.5)
    ax.plot([415, 415], [20, 77], c=L, lw=0.6)
    txt(
        ax,
        1,
        99,
        "B    Net openings beyond a minimum lead",
        ha="left",
        weight="bold",
        size=9.4,
        bbox=dict(facecolor="white", edgecolor="none", pad=2),
    )

    def y(n):
        return 157 - 7 * n

    for n in [0, 3, 6]:
        txt(ax, start - 7, y(n), str(n), c=K, ha="right")
        ax.plot([start, end], [y(n), y(n)], color=K if n == 0 else L, lw=0.66)
    txt(ax, 1, 134, "Both groups", ha="left", weight="bold")
    txt(ax, 1, 147, "Notice less", ha="left", c=K)
    txt(ax, 1, 158, "Learn", ha="left", c=K)
    days = np.arange(184)
    value = np.array([z.loc[z.Days > n, "Sign"].sum() for n in days])
    ax.step(x(days), y(value), where="post", color=I, lw=1.6)
    for n in [0, 30, 60, 90]:
        xx = x(n)
        yy = y(value[n])
        ax.scatter(
            [xx], [yy], s=25, zorder=3, c=T if n == 30 else I, edgecolors="white", linewidths=0.6
        )
        txt(
            ax,
            xx + (6 if n == 0 else 1),
            yy - 9,
            "%+d" % value[n],
            weight="bold",
            c=T if n == 30 else I,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.5),
        )
    txt(ax, 409, 124, "12 gains", c=T, weight="bold", size=9.2)
    txt(ax, 409, 137, "7 losses", c=R, weight="bold", size=9.2)
    ax.plot([370, 448], [147, 147], color=I, lw=0.7)
    txt(ax, 409, 158, "+5 warnings", weight="bold", size=9.3)
    txt(ax, (start + end) / 2, 201, "Days after the screening decision", weight="bold")
    save(fig, 7)


def figure_8():
    """Observed dates and opportunity at minimum turnover."""
    f, a = display(140)
    cases = sheet("ChangedCases").query(
        'Sample=="Archive" and Policy=="Reopen" and Against=="Minimum"'
    )
    label(a, 2, 8, "A   Archive     Days before the ruling")
    label(a, 245, 8, "B   Second     Warnings at minimum turnover")
    x = lambda d: 45 + d * 0.993
    a.add_patch(Rectangle((45, 27), x(30) - 45, 71, color=SL, lw=0))
    seg(a, x(30), 21, x(30), 83, K, 0.65, ls="--")
    txt(a, x(30) + 4, 23, "30 days", "left", K, size=8.3)
    for i, (side, y, c, marker) in enumerate([("In", 48, T, "o"), ("Out", 78, R, "s")]):
        d = cases.query("Side==@side").sort_values("Days")
        txt(a, 2, y, ["Gain", "Loss"][i], "left", c, "bold", 9)
        seg(a, 45, y, x(181), y, L, 0.85)
        for e in d.itertuples():
            t = x(e.Days)
            a.scatter(t, y, s=31, fc=c, ec="white", linewidth=0.55, marker=marker, zorder=6)
            if e.Inside == 0:
                a.scatter(t, y, s=101, fc="none", ec=c, linewidth=1, zorder=5)
            txt(a, t, y + (-12 if not i else 12), str(e.Days), c=c, weight="bold", size=8.3)
    for i in range(0, 181, 60):
        seg(a, x(i), 99, x(i), 102, K, 0.6)
        txt(a, x(i), 110, str(i), c=K, size=8.1)
    seg(a, x(0), 99, x(180), 99, K, 0.6)
    seg(a, 234, 2, 234, 137)
    a.scatter(7, 129, s=62, fc="none", ec=T, lw=0.9)
    a.scatter(7, 129, s=13, fc=T, ec="none")
    txt(a, 17, 129, "Missing from all 24 proposals", "left", T, "bold", 8.5)
    trial = sheet("OrderLimits").query("Sample=='Second'")[["Ordered", "Dual", "Free"]].sum()
    bounds = sheet("Freedom").query("Sample=='Second' and Lead==30")
    actual = int(bounds.ActualMin.sum())
    scope = sheet("Scope").query("Sample=='Second'")
    ceiling = int((scope.Early - scope.Missed).sum())
    assert int(bounds.MaxM.sum()) == int(trial.Free) == 92
    assert actual == ceiling == 88
    data = [
        ("Observed", actual),
        ("Existing candidates", ceiling),
        ("Lower estimate", trial.Ordered),
        ("Both estimates", trial.Dual),
        ("No priority rule", trial.Free),
    ]
    for i, (name, h) in enumerate(data):
        y = [29, 59, 80, 101, 122][i]
        c = I if i == 0 else B
        txt(a, 246, y, name, "left", c, "bold" if not i else "normal", 8.6)
        txt(a, 344, y, str(h), "left", c, "bold", 9.2)
        for j in range(5):
            t = 371 + j * 19
            if j == 0:
                a.scatter(t, y, s=34, c=c, marker="s", lw=0)
            else:
                a.scatter(
                    t,
                    y,
                    s=43,
                    fc=c if h >= j + 88 else "white",
                    ec=c if h >= j + 88 else "#BCCBD1",
                    lw=0.85,
                    marker="o",
                )
    seg(a, 245, 43, 455, 43)
    txt(
        a,
        455,
        43,
        "  Upper bounds in hindsight",
        "right",
        K,
        size=7.7,
        bbox=dict(ec="none", fc="white", pad=0.6),
    )
    save(f, 8)


def figure_9():
    """Remaining loss at fixed outside counts."""
    a0 = sheet("CommonPrice").query("Q>0").copy()
    a0["difference"] = (a0.Without - a0.With).astype(int)
    assert a0.difference.tolist() == [426, 354, 266, 1230, 266, 271, 6027]
    f, a = display(160)
    label(a, 2, 9, "A   The same firm at each outside count")
    txt(a, 2, 24, "Loss if the firm must enter, in millionths", ha="left", c=K, size=8.2)
    label(a, 292, 9, "B   Loss at the best count")
    seg(a, 280, 4, 280, 154)
    for v in [0, 2000, 4000, 6000]:
        y = 129 - v * 0.0143
        seg(a, 33, y, 268, y, K if v == 0 else L, 0.65)
        txt(a, 28, y, format(v, ","), "right", K, size=8.0)
    for row in a0.itertuples():
        x = 51 + 33 * (row.Q - 1)
        v = row.difference
        y = 129 - v * 0.0143
        c = T if v == 266 else B
        seg(a, x, 129, x, y, c, 1.15)
        a.scatter(x, y, marker="D" if v == 266 else "o", s=26, fc=c, ec="white", lw=0.55, zorder=5)
        txt(a, x, y - 10, format(v, ","), c=c, weight="bold", size=8.6)
        txt(a, x, 139, str(row.Q), size=8.6)
    txt(a, 151, 153, "Number of outsiders admitted", c=I, size=8.4)
    vals = sheet("CommonPrice")
    base = int(vals.Best.max() - vals.With.max())
    low = int(a0.difference.min())
    assert base == 1327 and low == 266
    for y, lab, v, c in [(47, "No payment", base, I), (97, "Any payment by count", low, T)]:
        txt(a, 292, y - 17, lab, ha="left", c=K, size=8.5)
        seg(a, 292, y, 418, y, L, 1)
        seg(a, 292, y, 292 + 126 * v / base, y, c, 5, solid_capstyle="butt")
        txt(a, 457, y, format(v, ","), "right", c, "bold", 10)
    seg(a, 292, 118, 457, 118)
    a.scatter(296, 131, s=24, marker="D", c=T, lw=0)
    txt(a, 306, 131, "Counts 3 and 5 tie for the", ha="left", c=I, size=8.6)
    txt(a, 306, 145, "smallest remaining loss.", ha="left", c=I, size=8.6)
    save(f, 9)


def figure_S1():
    """Shares from the conditional distribution of Learn across both amendment cohorts."""
    # Frozen output of the tie calculation. Screening.tie_law and verify_windows
    # give the integer construction from Remainders, Columns and Extremes.
    values = evidence["schedule_shares"]
    distribution = pd.DataFrame(values, columns=["Warnings", "Share"])
    assert len(distribution) == 23
    f, a = display(240)

    def X(k):
        return 35 + 18.4 * (k - 1038)

    def Y(s):
        return 150 - s * 440

    txt(
        a,
        1,
        8,
        "A    Which warning counts are common among optimal lists?",
        ha="left",
        weight="bold",
        size=10.6,
    )
    txt(
        a,
        1,
        25,
        "Share of optimal Learn schedules across the two amendment cohorts",
        ha="left",
        size=8.7,
        c=K,
    )
    for y in (0, 0.1, 0.2):
        a.plot([25, 450], [Y(y)] * 2, c=L, lw=0.55)
        txt(a, 20, Y(y), f"{y:.0%}", c=K, size=7.7, ha="right")
    for i, r in distribution.iterrows():
        k = int(r.Warnings)
        color = I if k < 1057 else (T if k == 1057 else R)
        a.plot([X(k), X(k)], [150, Y(r.Share)], c=color, lw=2.1)
        a.scatter(
            [X(k)],
            [Y(r.Share)],
            color=color,
            zorder=5,
            s=15 if k != 1057 else 26,
            marker="o" if k < 1057 else ("D" if k == 1057 else "s"),
            linewidth=0,
        )
        if (k - 1038) % 3 == 0 or k in [1052, 1057, 1060]:
            if k in [1053, 1056, 1059]:
                continue
            txt(
                a,
                X(k),
                161,
                f"{k:,}",
                size=7.7,
                weight="bold" if k in [1052, 1057] else "normal",
                c=T if k == 1057 else K,
            )
    txt(a, 34, 59, "All 23 counts", weight="bold", ha="left", size=9.4)
    txt(a, 34, 73, "are attainable at", ha="left", size=8.6, c=K)
    txt(a, 34, 85, "the same objective", ha="left", size=8.6, c=K)
    txt(a, 34, 97, "and turnover.", ha="left", size=8.6, c=K)
    for k, lab, y, c in [(1052, "Recorded Learn", 47, I), (1057, "Notice", 99, T)]:
        a.plot(
            [X(k), X(k)],
            [y + 8, Y(float(distribution.loc[distribution.Warnings.eq(k), "Share"].iloc[0])) - 5],
            color=c,
            lw=0.85,
            ls=(0, (2.3, 2)),
        )
        txt(a, X(k) + (19 if k == 1052 else 0), y, lab, size=8.4, weight="bold", c=c)
    a.plot([X(1058) - 7, X(1060) + 6], [143] * 2, c=R, lw=0.9)
    txt(a, X(1059), 132, "Higher", size=8.1, weight="bold", c=R)
    a.plot([0, 456], [176] * 2, c=L, lw=0.8)
    txt(
        a,
        1,
        189,
        "B    Comparison with the 1,057 warnings from Notice",
        ha="left",
        weight="bold",
        size=10.3,
    )
    txt(
        a,
        1,
        203,
        "Equivalent frequencies per million schedules under uniform tie breaking",
        ha="left",
        size=8.6,
        c=K,
    )
    for x, label, sel, c in [
        (1, "Fewer", distribution.Warnings < 1057, I),
        (184, "Equal", distribution.Warnings == 1057, T),
        (333, "More", distribution.Warnings > 1057, R),
    ]:
        txt(a, x, 224, label, c=c, weight="bold", ha="left", size=9.4)
        txt(
            a,
            x + 49,
            224,
            f"{distribution.loc[sel, 'Share'].sum() * 1e6:,.2f}",
            c=c,
            weight="bold",
            ha="left",
            size=11.8,
        )
    save(f, "S1")


def figure_S2():
    """Range of optimal warnings by date."""
    a = (
        sheet("Extremes")
        .query('Sample=="Legacy"')
        .pivot(index="Date", columns="Plan", values=["Low", "High", "Actual"])
    )
    a.index = [(int(n[2:]), n[1]) for n in a.index]
    idx = sorted(a.index)
    fig, ax = display(266)
    txt(
        ax,
        0,
        8,
        "A    Notice less Learn at each Legacy decision",
        weight="bold",
        ha="left",
        size=9.4,
    )
    for key, start, t in [("A", 102, "April"), ("O", 308, "October")]:
        txt(ax, start + 43, 28, t, weight="bold")

        def x(v):
            return start + v * 19

        for v in [-3, -2, 0, 2, 4]:
            ax.plot([x(v)] * 2, [41, 186], lw=0.9 if not v else 0.48, c=K if not v else L)
            txt(ax, x(v), 196, ("0" if v == 0 else f"{v:+d}").replace("-", "−"), c=K)
        for y in range(2016, 2027):
            z = 47 + 13.4 * (y - 2016)
            if key == "A":
                txt(ax, 1, z, str(y), ha="left")
            if (y, key) not in idx:
                txt(
                    ax,
                    start,
                    z,
                    "No screen",
                    c=K,
                    size=8,
                    bbox=dict(facecolor="white", edgecolor="none", pad=1),
                )
                continue
            r = a.loc[[(y, key)]].iloc[0]
            n = r.Actual.Notice
            l = n - r.High.Learn
            h = n - r.Low.Learn
            b = n - r.Actual.Learn
            ax.plot([x(l), x(h)], [z] * 2, color=B, lw=2)
            ax.scatter([x(l), x(h)], [z] * 2, c=B, marker="|", s=43)
            ax.scatter(
                [x(b)],
                [z],
                s=28,
                color=T if b > 0 else R if b < 0 else I,
                edgecolors="white",
                linewidths=0.65,
                zorder=3,
            )
    ax.plot([0, 460], [208, 208], c=L, lw=0.8)
    txt(ax, 0, 222, "B    All 21 Legacy decisions", ha="left", weight="bold", size=9.4)
    for n in [-5, 0, 3, 17]:
        pos = 203 + (n + 5) * 11
        if n == -5:
            ax.plot([pos, pos + 242], [234] * 2, color=B, lw=2.4)
        if n == 3:
            ax.scatter([pos], [234], c=T, s=39, edgecolors="white", zorder=3)
        else:
            ax.scatter([pos], [234], c=K if n == 0 else B, marker="|", s=90)
        txt(ax, pos, 250, ("0" if n == 0 else f"{n:+d}").replace("-", "−"), weight="bold")
    txt(ax, 0, 238, "Dots show the lists used.", ha="left", c=K)
    txt(ax, 0, 250, "Lines span all optimal counts.", ha="left", c=K)
    save(fig, "S2")


def figure_S3():
    """Action by date and changes relative to Closed."""
    f, a = display(344)
    label(a, 1, 8, "The decision at each screen")
    data = sheet("Scope")
    d = (
        sheet("ScopePairs")
        .query("Policy=='Reopen' and Against=='Closed'")
        .groupby("Sample")[["Moves", "In30", "Out30"]]
        .sum()
    )
    for x, st, c, m in [(7, "Keep", K, "_"), (78, "Reorder only", B, "s"), (176, "Open", T, "o")]:
        a.plot(x, 28, marker=m, ms=6, mfc="white" if m == "s" else c, mec=c, mew=1)
        txt(a, x + 10, 28, st, "left", c)
    for x, t in [(332, "New"), (389, "Moves"), (451, "Early")]:
        txt(a, x, 29, t, "right", I, "bold")
    order = "Archive Late Legacy Seasoned Recent Second Third Frequent H Known First Repeat Trade Arrival Capped Reused".split()
    for i, n in enumerate(order):
        y = 49 + 16.5 * i + (i >= 8) * 9
        if i in [0, 8]:
            seg(a, 1, y - 10, 457, y - 10)
        aa = data[data.Sample == n].sort_values(["Year", "Month"])
        txt(a, 2, y, n, "left", I, "bold" if i < 8 else "normal")
        for j, u in enumerate(aa.itertuples()):
            x = 70 + j * 10.65
            if u.Fee > 0:
                a.scatter(x, y, s=39, marker="o", fc=T, ec="none")
            elif u.Internal > 0:
                a.scatter(x, y, s=26, marker="s", fc="white", ec=B, lw=1.1)
            else:
                seg(a, x - 2.7, y, x + 2.7, y, K, 1.3)
        row = d.loc[n]
        for x, u in [(332, aa.Introduced.sum()), (389, row.Moves), (451, row.In30 - row.Out30)]:
            label0 = ("+" if u > 0 and x > 332 else "") + str(u).replace("-", "−")
            txt(
                a,
                x,
                y,
                label0,
                "right",
                T if u > 0 and x == 451 else R if u < 0 else I if u else K,
                "bold" if u else "normal",
            )
    seg(a, 1, 318, 457, 318)
    txt(
        a,
        1,
        332,
        "Each row starts at its first date. Changes in work and warnings use Closed as the reference.",
        "left",
        K,
        size=8.1,
    )
    save(f, "S3")


def figure_S4():
    """Access to missed warnings under two workload caps."""
    f, a = display(247)
    x = lambda t: 119 + t * 2.64
    label(a, 1, 9, "Which warnings could enter a list that missed them?")
    for u, c, y, h in [
        (0, T, 29, "At minimum moves"),
        (151, B, 29, "Only with more moves"),
        (307, "#A0AFB5", 29, "Outside the cap"),
    ]:
        seg(a, u + 3, y, u + 14, y, c, 5)
        txt(a, u + 20, y, h, "left")
    a0 = sheet("AdmissionTest").query("Lead==30").groupby("Sample").sum(numeric_only=True)
    for k, s in enumerate(["Archive", "Late", "Legacy", "Seasoned", "Recent", "Second"]):
        z = a0.loc[s]
        n = z.Unseen
        y = 62 + 25 * k
        txt(a, 1, y, s, "left", I, "bold", 9)
        txt(a, 106, y, f"{int(n):,}", "right", I)
        a.barh(y, 264, height=10, left=119, color="#BFCBD0")
        a.barh(y, 264 * z.Full / n, height=10, left=119, color=B)
        a.barh(y, 264 * z.Same / n, height=10, left=119, color=T)
        txt(a, 455, y, str(int(z.Same)) + " / " + str(int(z.Full)), "right", I, "bold")
    txt(a, 106, 46, "Missed", "right", K)
    txt(a, 455, 46, "At min / cap", "right", K)
    for k in [0, 25, 50, 75, 100]:
        txt(a, x(k), 206, str(k) + "%", c=K)
        for j in range(5):
            seg(a, x(k), 69 + 25 * j, x(k), 79 + 25 * j, L, 0.7)
    seg(a, 1, 219, 458, 219)
    txt(
        a,
        1,
        235,
        "Each file is tested separately. Within a date several files can compete for the same slot.",
        "left",
        I,
        "bold",
        8.9,
    )
    save(f, "S4")


def figure_S5():
    """Admission losses and priority changes."""
    f, a = display(341)
    data = sheet("Precedence").query("Date=='QA2017'").copy()
    data["Rank"] = data.Loss.rank(method="average")
    yy = data.query("Early==1")
    assert len(data) == 938 and len(yy) == 10
    label(a, 2, 9, "A   April 2017     Admission loss and priority gaps point to different firms")
    txt(
        a,
        3,
        26,
        "Smallest priority gap that admission would have to allow, in millionths",
        "left",
        K,
        size=8.4,
    )
    X = lambda r: 45 + (r - 1) * 0.422
    Y = lambda y: 176 - y * 0.0086
    for j in [0, 5000, 10000, 15000]:
        seg(a, 171 if j == 15000 else 45, Y(j), 445, Y(j))
        txt(a, 37, Y(j), format(j, ","), "right", K, size=8.2)
    for j in [1, 200, 400, 600, 800, 938]:
        seg(a, X(j), 176, X(j), 180, K, 0.7)
        txt(a, X(j), 188, str(j), c=K, size=8.2)
    a.scatter(X(data.Rank), Y(data.Gap), s=6, c="#A1B8C4", alpha=0.76, ec="none", zorder=2)
    a.scatter(X(yy.Rank), Y(yy.Gap), s=35, fc="white", ec=R, lw=1.15, zorder=4)
    a.scatter(X(yy.Rank), Y(yy.Gap), s=6, fc=R, ec="none", zorder=5)
    seg(a, 52, 123, X(302), Y(4889), I, 0.7)
    txt(a, 51, 105, "Rank 302    /    59 days", "left", I, "bold", 8.6)
    txt(
        a,
        51,
        117,
        "At least 11 of 16 priorities overturned",
        "left",
        K,
        size=8.1,
        bbox=dict(ec="none", fc="white", pad=0.45),
    )
    seg(a, 333, 159, X(661.5), Y(2948), T, 0.8)
    txt(a, 337, 158, "149 days", "left", T, "bold", 8.5)
    txt(a, 337, 169, "Gap 2,948", "left", K, size=8.1)
    a.scatter(54, 47, s=35, fc="white", ec=R, lw=1.15)
    a.scatter(54, 47, s=6, fc=R, ec="none")
    txt(a, 65, 47, "10 missed warnings", "left", R, "bold", 8.4)
    a.scatter(54, 61, s=10, c="#8BA7B4", lw=0)
    txt(a, 65, 61, "928 other reachable firms", "left", K, size=8.4)
    txt(
        a,
        245,
        204,
        "Rank by the loss from requiring one firm, from lowest to highest",
        c=I,
        size=8.6,
    )
    seg(a, 2, 216, 458, 216)
    label(a, 2, 230, "B   Second     Maximum warnings across 21 dates at minimum turnover")
    x = lambda g: 47 + g * 0.065
    y = lambda v: 298 - (v - 89) * 16
    path = sheet("GapPath").query("Sample=='Second' and Gap>0").sort_values("Gap")
    last = 89
    prev = 0
    for j in range(89, 93):
        seg(a, 45, y(j), 446, y(j), L, 0.55)
        txt(a, 36, y(j), str(j), "right", I, "bold", 8.5)
    for i, (gap, date) in enumerate(zip(path.Gap, ["Oct 2016", "Apr 2017", "Apr 2017"])):
        seg(a, x(prev), y(last), x(gap), y(last), T, 1.55)
        seg(a, x(gap), y(last), x(gap), y(last + 1), T, 1, ls=":")
        a.scatter(x(gap), y(last + 1), s=24, c=T, ec="white", lw=0.4, zorder=4)
        txt(
            a,
            x(gap) - 5,
            y(last + 1) - 6,
            date,
            "right",
            T,
            "bold",
            8.4,
            bbox=dict(fc="white", ec="none", pad=0.6),
        )
        prev = gap
        last += 1
    seg(a, x(prev), y(last), 446, y(last), T, 1.55)
    for g in [0, *path.Gap]:
        seg(a, x(g), y(89), x(g), 303, K, 0.55)
        txt(a, x(g), 312, format(g, ","), c=K, size=8.2)
    txt(a, 245, 329, "Permitted gap in lower estimates, in millionths", c=I, size=8.6)
    save(f, "S5")


def figure_S6():
    """Active receiving minutes in balanced selections."""
    f, a = display(179)
    label(a, 1, 9, "Active minutes on a switch to a new recipient minus a returning recipient")
    z = (
        sheet("Familiarity")
        .query("Metric=='Active'")
        .groupby(["Layer", "Criterion"])[["Pairs", "Difference"]]
        .sum()
    )
    dx = lambda x: 262 + x * 17
    for t in [-6, -4, -2, 0, 2, 4, 6]:
        seg(a, dx(t), 46, dx(t), 136, K if not t else L, 1 if not t else 0.55)
        txt(a, dx(t), 34, str(t).replace("-", "−"), c=K)
    txt(a, 1, 34, "Balance within", "left", K)
    txt(a, 135, 34, "Per arm", "right", K)
    txt(a, 454, 34, "Blind choice", "right", K)
    for i, (tag, name) in enumerate(
        [("Wait", "Wait"), ("Stage", "Wait + stage"), ("Quarter", "Also quarter")]
    ):
        y = 59 + 31 * i
        w = z.loc[tag]
        txt(a, 1, y, name, "left", I, "bold" if i == 1 else "normal", 9)
        txt(a, 135, y, f"{w.Pairs.iat[0]:,}", "right")
        v = w.Difference / w.Pairs / 60000
        seg(a, dx(v.Min), y, dx(v.Max), y, B, 1.9)
        for n in (v.Min, v.Max):
            seg(a, dx(n), y - 4, dx(n), y + 4, B, 1.55)
        a.scatter(dx(v.Blind), y, s=58, fc=T, ec="white", lw=0.8, zorder=3)
        txt(a, 454, y, f"{v.Blind:.2f}".replace("-", "−"), "right", T, "bold", 9.4)
    seg(a, 1, 144, 459, 144)
    txt(
        a,
        1,
        159,
        "The dot ignores duration. The segment spans all maximum balanced selections.",
        "left",
        I,
        "bold",
        8.9,
    )
    txt(
        a,
        1,
        173,
        "Both arms change worker. Bars describe allocation sensitivity, not sampling uncertainty.",
        "left",
        K,
    )
    save(f, "S6")


def figure_S7():
    """Reciprocal handoffs in validation records."""
    f, a = display(217)
    label(a, 1, 9, "A    Four distinct applications")
    label(a, 214, 9, "B    Minutes per resumed review")
    for i, x in enumerate([83, 146]):
        txt(a, x, 39, "To " + ("A" if i == 0 else "B"), weight="bold")
    for i, y in enumerate([68, 112]):
        txt(a, 1, y, "From " + ("A" if i == 0 else "B"), "left", I, "bold")
        for j, x in enumerate([83, 146]):
            c, lt = (T, TL) if i != j else (K, SL)
            a.add_patch(Rectangle((x - 30, y - 20), 60, 40, fc=lt, ec="none"))
            txt(a, x, y - 6, "AB"[i] + " → " + "AB"[j], c=c, weight="bold", size=10)
            txt(a, x, y + 8, "Transfer" if i != j else "Continue", c=c, size=8.2)
    txt(a, 1, 157, "Two changes and two continuations", "left", I, size=8.2)
    txt(a, 1, 171, "balance both staff roles in every set.", "left", I, size=8.2)
    w = (
        sheet("Reciprocal")
        .query("Measure=='Active' and Intake=='Flexible'")
        .groupby(["Match", "Choice"], as_index=False)[["Pairs", "Difference"]]
        .sum()
    )
    xp = lambda z: 366 + 6.13 * z
    seg(a, xp(0), 32, xp(0), 147, K, 0.75, ls="--")
    for i, (key, name) in enumerate([("Pool", "Pooled"), ("Wait", "Wait"), ("Quarter", "Quarter")]):
        y = 51 + 39 * i
        x = w.query("Match==@key").set_index("Choice")
        t = x.Difference / (x.Pairs * 120000)
        txt(a, 213, y - 5, name, "left", I, "bold", 8.4)
        txt(a, 213, y + 6, str(int(x.Pairs.iloc[0])) + " sets", "left", K, size=7.8)
        seg(a, xp(t.Low), y, xp(t.High), y, B, 1.6)
        for z in [t.Low, t.High]:
            seg(a, xp(z), y - 3, xp(z), y + 3, B, 0.8)
            txt(a, xp(z), y - 10, format(z, ".1f").replace("-", "−"), c=B, size=8)
        a.scatter(xp(t.Blind), y, s=38, marker="D", fc=T, ec="white", lw=0.5, zorder=4)
        txt(
            a,
            xp(t.Blind),
            y + 11,
            format(t.Blind, ".2f").replace("-", "−"),
            c=T,
            weight="bold",
            size=8,
            bbox=dict(facecolor="white", edgecolor="none", pad=0.3),
        )
    txt(a, 365, 166, "Transfer minus continuation", c=K, size=8.3)
    seg(a, 1, 184, 457, 184)
    a.scatter(7, 199, s=29, marker="D", fc=T, ec="none")
    txt(a, 17, 199, "Selection without durations", "left", T)
    seg(a, 202, 199, 223, 199, B, 1.6)
    txt(a, 233, 199, "Range over maximum sets", "left", B)
    save(f, "S7")


def main():
    global evidence, destination
    parser = argparse.ArgumentParser(
        description="Render all sixteen vector figures from the reported values."
    )
    parser.add_argument(
        "--output", type=Path, default=Path("Rendered_Figures"), help="new or empty output folder"
    )
    destination = parser.parse_args().output
    destination.mkdir(exist_ok=True, parents=True)
    if any(destination.iterdir()):
        parser.error("Choose a new or empty folder to preserve previous files.")
    evidence = load_data()
    try:
        for plot in (
            figure_1,
            figure_2,
            figure_3,
            figure_4,
            figure_5,
            figure_6,
            figure_7,
            figure_8,
            figure_9,
            figure_S1,
            figure_S2,
            figure_S3,
            figure_S4,
            figure_S5,
            figure_S6,
            figure_S7,
        ):
            plot()
    finally:
        evidence.clear()
        sheet.cache_clear()


if __name__ == "__main__":
    main()
