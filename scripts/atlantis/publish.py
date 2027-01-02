"""Publish the two live SVGs without modifying the checkout or the old output branch."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from generate_atlantis import FILES, validate

REF = "refs/heads/atlantis-output"


def publish() -> bool:
    for name in FILES:
        validate((Path("dist")/name).read_bytes(), live=True)
    with TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=str(Path(tmp)/"index"))

        def git(*args: str) -> str:
            return subprocess.run(["git", *args], env=env, check=True, text=True,
                                  stdout=subprocess.PIPE).stdout.strip()

        parent = []
        if git("ls-remote", "--heads", "origin", REF):
            git("fetch", "--no-tags", "--depth=1", "origin", REF)
            sha = git("rev-parse", "FETCH_HEAD")
            parent = ["-p", sha]
            git("read-tree", sha)
        else:
            git("read-tree", "--empty")
        for name in FILES:
            blob = git("hash-object", "-w", "--", f"dist/{name}")
            git("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}")
        tree = git("write-tree")
        if parent and git("rev-parse", sha+"^{tree}") == tree:
            print("Images unchanged. No commit needed.")
            return False
        commit = git("-c", "user.name=github-actions[bot]", "-c",
                     "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                     "commit-tree", tree, *parent, "-m", "Refresh Atlantis calendar")
        git("push", "origin", commit+":"+REF)
        print("Updated atlantis-output with two validated images.")
        return True


if __name__ == "__main__":
    if os.getenv("GITHUB_ACTIONS") != "true" or os.getenv("GITHUB_REPOSITORY") != "tn-cera/tn-cera":
        raise SystemExit("Publication runs only inside the tn-cera profile workflow.")
    publish()
