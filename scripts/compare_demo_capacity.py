"""Re-rank a single fictional fitted score vector at two completed-day limits."""
from .monitor_synthetic import START, WEEK, payments, score, snapshot
from .xente_ranking import select


def main():
    batch, labels = score(payments())
    print("Fictional completed days | 48-hour delay | no operational estimates")
    for slots in (10, 5):
        comparison = batch.copy()
        for method in ("amount", "model"):
            chosen = select(batch, method, slots, False)
            comparison[method + "_review"] = comparison.index.isin(chosen)
        for start in (START, START + WEEK):
            week = snapshot(comparison, labels, start)
            for method in ("amount", "model"):
                result = week[method]
                if result["reviewed"] != 7 * slots or result["mature_reviews"] != 5 * slots:
                    raise RuntimeError("Review or maturity count changed")
                print(start.date(), method, slots, "per day", result["reviewed"], "reviews",
                      result["hits"], "hits among", result["mature_reviews"],
                      "mature reviews out of", week["flags"], "available flags")


if __name__ == "__main__":
    main()
