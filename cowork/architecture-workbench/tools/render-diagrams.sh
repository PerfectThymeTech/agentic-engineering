#!/usr/bin/env bash
# Render the diagram sources of an Architecture tree (design §15.6).
#
# Usage: render-diagrams.sh ARCHITECTURE_ROOT CYCLE [DIA-### ...]
#
# Reads 04-Diagrams/src/*.mmd and *.drawio (or only the given IDs) and writes
# 04-Diagrams/rendered/CYCLE/<name>.svg and <name>.png (PNG up to 1920 px wide
# or high, for slides).
#
# Renderers:
#   Mermaid   mmdc from @mermaid-js/mermaid-cli 10 or later (uses --size).
#             Override with MMDC, for example
#             MMDC="npx -y @mermaid-js/mermaid-cli" or MMDC="mmdc -p puppeteer.json".
#             Puppeteer needs a browser: set PUPPETEER_EXECUTABLE_PATH to Chrome
#             or Edge, or pass a puppeteer config with -p.
#   draw.io   the draw.io desktop CLI (drawio, draw.io, or DRAWIO=...).
#
# Exit codes: 0 everything rendered; 3 a renderer is missing or failed, so
# those diagrams stay source only. That's a warning, not an error: the sources
# are the artifacts. Either way, run `workbench.py diagrams sync --root ROOT
# --cycle CYCLE` afterwards: it records the rendered files, or renderStatus
# source-only, in diagrams.json (design v3.1, §23).
set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "usage: $0 ARCHITECTURE_ROOT CYCLE [DIA-### ...]" >&2
  exit 2
fi

root="$1"
cycle="$2"
shift 2
src="${root}/04-Diagrams/src"
out="${root}/04-Diagrams/rendered/${cycle}"

if [[ ! "${cycle}" =~ ^C[0-9]{3,}$ ]]; then
  echo "error: cycle must look like C004" >&2
  exit 2
fi
if [[ ! -d "${src}" ]]; then
  echo "error: ${src} doesn't exist" >&2
  exit 2
fi

read -r -a mmdc <<< "${MMDC:-mmdc}"
drawio="${DRAWIO:-}"
if [[ -z "${drawio}" ]]; then
  for candidate in drawio draw.io; do
    if command -v "${candidate}" > /dev/null 2>&1; then
      drawio="${candidate}"
      break
    fi
  done
fi

selected() {
  local name="$1"
  if [[ ${#ids[@]} -eq 0 ]]; then
    return 0
  fi
  for id in "${ids[@]}"; do
    [[ "${name}" == "${id}"* ]] && return 0
  done
  return 1
}

ids=("$@")
helper="$(dirname "$0")/workbench.py"
python_cmd=python3
command -v python3 >/dev/null || python_cmd=python
record_render() {
  [[ "${stem}" =~ ^(DIA-[0-9]{3,})(-|$) ]] || { echo "error: invalid diagram ID: ${stem}" >&2; return 2; }
  "${python_cmd}" "${helper}" diagrams record --root "${root}" --cycle "${cycle}" \
    --id "${BASH_REMATCH[1]}" --source-digest "${source_digest}" --outputs "${stem}.svg" "${stem}.png"
}
mkdir -p "${out}"
missing=0
failed=0
rendered=0

shopt -s nullglob
for file in "${src}"/*.mmd "${src}"/*.drawio; do
  name="$(basename "${file}")"
  stem="${name%.*}"
  selected "${stem}" || continue
  source_digest="$("${python_cmd}" -c 'import hashlib, pathlib, sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "${file}")"
  case "${name}" in
    *.mmd)
      if ! command -v "${mmdc[0]}" > /dev/null 2>&1; then
        echo "source-only ${stem}: Mermaid renderer '${mmdc[0]}' not found"
        missing=1
        continue
      fi
      if "${mmdc[@]}" -q -i "${file}" -o "${out}/${stem}.svg" -b white \
        && "${mmdc[@]}" -q -i "${file}" -o "${out}/${stem}.png" -b white --size 1920; then
        record_render
        echo "rendered ${cycle}/${stem}.svg ${cycle}/${stem}.png"
        rendered=$((rendered + 1))
      else
        echo "source-only ${stem}: Mermaid rendering failed"
        failed=1
      fi
      ;;
    *.drawio)
      if [[ -z "${drawio}" ]] || ! command -v "${drawio}" >/dev/null 2>&1; then
        echo "source-only ${stem}: draw.io CLI not found"
        missing=1
        continue
      fi
      if "${drawio}" --export --format svg --output "${out}/${stem}.svg" "${file}" \
        && "${drawio}" --export --format png --width 1920 --output "${out}/${stem}.png" "${file}"; then
        record_render
        echo "rendered ${cycle}/${stem}.svg ${cycle}/${stem}.png"
        rendered=$((rendered + 1))
      else
        echo "source-only ${stem}: draw.io export failed"
        failed=1
      fi
      ;;
  esac
done

echo "${rendered} diagram(s) rendered into 04-Diagrams/rendered/${cycle}"
if [[ "${missing}" -ne 0 || "${failed}" -ne 0 ]]; then
  if [[ "${missing}" -ne 0 ]]; then echo "warning: renderer-unavailable" >&2; fi
  if [[ "${failed}" -ne 0 ]]; then echo "warning: render-failed" >&2; fi
  echo "Run workbench.py diagrams sync --root ${root} --cycle ${cycle} to verify current renders." >&2
  exit 3
fi
