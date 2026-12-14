"""Run only against the disposable two-worker local instance started here."""
from concurrent.futures import ThreadPoolExecutor
import os
import resource
import subprocess
import sys
import tempfile
import time
from statistics import median
import httpx


def main():
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, DATABASE_URL=f"sqlite:///{tmp}/test.db", CF_LIMIT_MODE="database",
                   CF_REQUIRE_VERIFIED="0", CF_TEST_MAIL="0", CF_COOKIE_SESSIONS="0")
        subprocess.run([sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"],
                       env=env, check=True)
        server = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.app:app", "--host",
                                   "127.0.0.1", "--port", "18766", "--workers", "2", "--no-access-log",
                                   "--no-proxy-headers"], env=env)
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Disposable server did not start")
                try:
                    if httpx.get("http://127.0.0.1:18766/api/v1/ready", trust_env=False).is_success:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(.1)
            else:
                raise TimeoutError()
            clients = []
            paths = []
            for n in range(4):
                c = httpx.Client(base_url="http://127.0.0.1:18766/api/v1/", trust_env=False, timeout=20)
                clients.append(c)
                data = {"email": f"load{n}@example.test", "password": os.urandom(12).hex()}
                c.post("auth/register", json=data).raise_for_status()
                c.headers["Authorization"] = "Bearer " + c.post("auth/login", json=data).json()["access_token"]
                org = c.post("organizations", json={"name": "Demo", "slug": f"load{n}"}).json()["id"]
                base = f"organizations/{org}/"
                brand = c.post(base + "brands", json={"name": "Fiction"}).json()["id"]
                for i in range(50):
                    c.post(base + "campaigns", json={"brand_id": brand, "title": f"Demo {i}",
                                                     "slug": f"sale{i}"}).raise_for_status()
                paths.append(base)

            seconds = int(os.getenv("CF_BENCH_SECONDS", "0"))
            if not 0 <= seconds <= 300:
                raise ValueError("Benchmark duration must be between zero and 300 seconds")

            def user(n):
                results = []
                deadline = time.monotonic() + seconds
                while len(results) < 150 or time.monotonic() < deadline:
                    k = len(results)
                    start = time.perf_counter()
                    response = clients[n].get(paths[n] + ("brands" if k % 3 == 0 else "campaigns"))
                    results.append(((time.perf_counter() - start) * 1000, response.status_code))
                return results

            with ThreadPoolExecutor(4) as pool:
                start = time.perf_counter()
                rows = [r for group in pool.map(user, range(4)) for r in group]
                elapsed = time.perf_counter() - start
            errors = sum(code != 200 for _, code in rows)
            times = sorted(t for t, _ in rows)
            from math import ceil
            p95, p99 = (times[ceil(len(times) * q) - 1] for q in (.95, .99))
            print(f"duration={elapsed:.2f}s n={len(rows)} errors={errors} throughput={len(rows)/elapsed:.1f}/s "
                  f"median={median(times):.2f}ms p95={p95:.2f}ms p99={p99:.2f}ms")
            for c in clients:
                c.close()
            if errors:
                raise RuntimeError("Workload failed")
        finally:
            server.terminate()
            server.wait(timeout=30)
            usage = resource.getrusage(resource.RUSAGE_CHILDREN)
            print(f"child_cpu_seconds={usage.ru_utime+usage.ru_stime:.2f} peak_rss_native={usage.ru_maxrss}")


if __name__ == "__main__":
    main()
