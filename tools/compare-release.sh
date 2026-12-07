#!/usr/bin/env bash
set -euo pipefail
input=$(realpath "${1:-examples/synthetic.csv}")
a=${2:-候選人甲}
b=${3:-候選人乙}
version=$(python -c 'from importlib.metadata import version; print(version("precinct-tie-analysis"))')
image="sparrom871/precinct-tie-backend-v2:$version"
out=$(mktemp -d -p "$(mkdir -p results && realpath results)" comparison-XXXXXXXX)
exec > >(tee "$out/run.log") 2>&1
set -x
commit=$(git rev-parse HEAD)
# Compare a clean, identified source tree.
git diff --quiet
git diff --cached --quiet
git status --short
sha256sum "$input"
command -v python
python --version
python -m pip freeze
docker version
docker pull "$image"
docker image inspect --format '{{json .RepoDigests}}' "$image"
image_commit=$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$image")
if [[ "$commit" != "$image_commit" ]]; then
    echo "Code versions differ: local $commit, image $image_commit." >&2
    exit 1
fi
for run in 1 2; do
    precinct-ties "$input" --a "$a" --b "$b" > "$out/local-$run.json"
done
docker run --rm -v "$input:/data/input.csv:ro" "$image" /data/input.csv --a "$a" --b "$b" > "$out/docker.json"
container=$(docker run --detach --rm -p 127.0.0.1::8000 --entrypoint uvicorn "$image" precinct_ties.api:app --host 0.0.0.0 --port 8000)
cleanup() {
    docker logs "$container" || true
    docker stop "$container" >/dev/null || true
}
trap cleanup EXIT
address=$(docker port "$container" 8000/tcp)
curl --fail --silent --show-error --retry 12 --retry-all-errors --retry-delay 1 "http://$address/health"
curl --fail --silent --show-error \
    --form "file=@$input;type=text/csv" --form-string "a=$a" --form-string "b=$b" \
    "http://$address/predict" > "$out/docker-api.json"
sha256sum "$out"/*.json
diff -u "$out/local-1.json" "$out/local-2.json"
diff -u "$out/local-1.json" "$out/docker.json"
# Preserve JSON values, types, and array order while normalizing formatting.
python -m json.tool --sort-keys "$out/local-1.json" "$out/local-normalized.json"
python -m json.tool --sort-keys "$out/docker-api.json" "$out/api-normalized.json"
diff -u "$out/local-normalized.json" "$out/api-normalized.json"
echo 'PASS: both local CLI runs, the Release CLI and the Release API agree.'
