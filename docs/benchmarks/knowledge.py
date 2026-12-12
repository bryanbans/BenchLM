"""Run from the checkout after installing the local engine and semantic model."""
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchlm.embeddings import Encoder
from benchlm.knowledge import Knowledge
from benchlm.spaces import create_or_update_space
from benchlm.storage import spaces_dir

QUERIES = {
    "AR-4712": "ledger-1712.txt",
    "How much vacation can I take?": "hr.txt",
    "Can I get my money back for driving to a customer?": "benefits.txt",
    "Should we shut the telescope building during a storm?": "weather.txt",
}


def run(encoder):
    if not encoder.path.exists():
        raise SystemExit("Install the embedding model from a linked Space first.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        spaces = root / "test" / "spaces"
        sid = create_or_update_space(name="Operations", base_dir=spaces)["id"]
        docs = root / "invoices"
        docs.mkdir()
        for i in range(2000):
            (docs / f"ledger-{i}.txt").write_text(
                f"Account AR-{i+3000}. Invoice for {i+60} cartons of optical filters. "
                "Delivery confirmed by receiving clerk. Net 30.")
        (docs / "benefits.txt").write_text(
            "Staff may claim reimbursement for mileage incurred while travelling to client sites.")
        (docs / "weather.txt").write_text(
            "Thunderstorms and high winds require closing the observatory dome.")
        (docs / "hr.txt").write_text("Employees are entitled to twenty days of paid annual leave.")
        library = Knowledge(spaces, encoder)
        start = time.monotonic()

        def api(action, **kwargs):
            return library.api(dict(space_id=sid, action=action, **kwargs))

        try:
            for action, field in [("link", "chunks"), ("enable", "embedded")]:
                api(action, path=str(docs))
                while api("status")[field] != 2003:
                    if time.monotonic() - start > 600:
                        raise TimeoutError(api("status")["status"])
                    time.sleep(.25)
                print(field, round(time.monotonic() - start, 2), "s elapsed", flush=True)
                for query, expected in QUERIES.items():
                    durations = []
                    for _ in range(5):
                        before = time.perf_counter()
                        hits = api("search", query=query)["hits"]
                        durations.append((time.perf_counter() - before) * 1000)
                    top = hits[0]["name"] if hits else None
                    print(query, top, round(statistics.median(durations), 1), "ms", flush=True)
                    if action == "enable" and top != expected:
                        raise AssertionError((query, top, expected))
        finally:
            library.close()


if __name__ == "__main__":
    run(Encoder(Path(sys.argv[1]) if len(sys.argv) > 1 else spaces_dir() / "knowledge"))
