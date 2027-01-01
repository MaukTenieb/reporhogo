"""weight.py brow.py ARGS: runs BrowRhogo, then says its peak of memory and the heavy modules it loaded."""
import atexit, resource, runpy, sys


def say():
    heavy = ("httpx", "h2", "trafilatura", "lxml.html", "markdownify", "playwright", "holders", "kits", "mind", "work", "hunt", "pypdf", "email", "http.client")
    print("peak", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024, "MB, loads", [x for x in heavy if x in sys.modules])


atexit.register(say)
sys.argv = sys.argv[1:]
sys.path.insert(0, ".")
runpy.run_path(sys.argv[0], run_name="__main__")
