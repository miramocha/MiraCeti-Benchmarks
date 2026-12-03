"""Serves the photo stage and saves its renders. Python 3.10+, standard library only.

The VRMs stay outside the repo: --vrm (her) is served at /avatar.vrm, each --other (other people, optional, up to
four, in order) at /other-<n>.vrm. --poses is a folder of .vrma files served at /poses/<name>.vrma; --her-pose and
each --other-pose (in --other order) name one of them. --background (optional) is an image served at /background,
shown as the back wall. The names, poses and whether there is a background are at /config.json. Renders POSTed
to /save/<name> land in --out.
    python tools/photo-stage/serve.py --vrm <her .vrm> [--other <.vrm> ...] [--poses <folder> --her-pose <name>
        --other-pose <name> ...] [--background <image>] --out <folder>
Then open http://127.0.0.1:8765/ (see tools/README.md for the page's options).
"""

import argparse
import json
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"^[\w.-]+\.(png|json)$")


class Handler(SimpleHTTPRequestHandler):
    vrm: Path
    others: list[Path]
    poses: Path | None
    background: Path | None
    config: dict
    out: Path

    def end_headers(self) -> None:
        # The page is edited while it runs; never let the browser serve an old stage.js.
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self) -> None:
        route = self.path.split("?")[0]
        if route == "/config.json":
            self.send_bytes(json.dumps(self.config).encode(), "application/json")
            return
        if route == "/background":
            if self.background is None:
                self.send_error(404, "no --background")
                return
            kind = "image/png" if self.background.suffix.lower() == ".png" else "image/jpeg"
            self.send_bytes(self.background.read_bytes(), kind)
            return
        pose = re.fullmatch(r"/poses/([\w.-]+)\.vrma", route)
        if pose:
            source = self.poses / f"{pose.group(1)}.vrma" if self.poses else None
            if source is None or not source.is_file():
                self.send_error(404, "no such pose")
                return
            self.send_bytes(source.read_bytes(), "model/gltf-binary")
            return
        other = re.fullmatch(r"/other-(\d+)\.vrm", route)
        if route == "/avatar.vrm" or other:
            index = int(other.group(1)) if other else None
            if index is not None and index >= len(self.others):
                self.send_error(404, "no such --other VRM")
                return
            source = self.vrm if index is None else self.others[index]
            self.send_bytes(source.read_bytes(), "model/gltf-binary")
            return
        super().do_GET()

    def send_bytes(self, data: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        name = self.path.removeprefix("/save/")
        if not self.path.startswith("/save/") or not NAME.match(name):
            self.send_error(400, "POST /save/<name>.png or .json")
            return
        body = self.rfile.read(int(self.headers["Content-Length"]))
        self.out.mkdir(parents=True, exist_ok=True)
        (self.out / name).write_bytes(body)
        self.send_response(204)
        self.end_headers()
        print(f"saved {self.out / name} ({len(body)} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vrm", type=Path, required=True)
    parser.add_argument("--other", type=Path, action="append", default=[], help="another person's VRM; give up to four")
    parser.add_argument("--poses", type=Path, help="folder of .vrma poses")
    parser.add_argument("--her-pose", help="pose name (file stem in --poses) for her")
    parser.add_argument("--other-pose", action="append", default=[], help="pose name for each --other, in order")
    parser.add_argument("--background", type=Path, help="image (JPEG or PNG) for the back wall")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    Handler.vrm = args.vrm.resolve()
    Handler.others = [path.resolve() for path in args.other]
    Handler.poses = args.poses.resolve() if args.poses else None
    Handler.background = args.background.resolve() if args.background else None
    Handler.config = {
        "others": [path.stem for path in args.other],
        "her_pose": args.her_pose,
        "other_poses": args.other_pose + [None] * (len(args.other) - len(args.other_pose)),
        "background": args.background is not None,
    }
    Handler.out = args.out.resolve()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), partial(Handler, directory=str(HERE)))
    print(f"photo stage on http://127.0.0.1:{args.port}/, saving to {Handler.out}")
    server.serve_forever()


if __name__ == "__main__":
    main()
