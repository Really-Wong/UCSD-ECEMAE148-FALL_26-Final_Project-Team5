#!/usr/bin/env bash
# Run inside a Nerfstudio environment with COLMAP, FFmpeg and an NVIDIA GPU.
set -euo pipefail

usage() {
    cat <<'USAGE'
Usage
  bash splat_pipeline.sh process INPUT.mp4|IMAGE_DIRECTORY NEW_DATASET_DIRECTORY
  bash splat_pipeline.sh models DATASET_DIRECTORY
  bash splat_pipeline.sh train DATASET_DIRECTORY MODEL_NUMBER EXPERIMENT_NAME
  bash splat_pipeline.sh export TRAINING_CONFIG.yml EXPORT_DIRECTORY
USAGE
}

fail() {
    echo "$*" >&2
    exit 1
}

has_model() {
    [[ -s "$1/images.bin" || -s "$1/images.txt" ]]
}

cmd=${1:-help}
if [[ $# -gt 0 ]]; then shift; fi
case "$cmd" in
    help|-h|--help)
        usage
        ;;
    process)
        [[ $# -eq 2 ]] || { usage >&2; exit 2; }
        [[ ! -e "$2" && ! -L "$2" ]] || fail "Choose a new dataset directory. $2 already exists."
        if [[ -d "$1" ]]; then
            args=(images)
        elif [[ -f "$1" ]]; then
            args=(video --num-frames-target 100)
        else
            fail "Input missing: $1"
        fi
        ns-process-data "${args[@]}" --data "$1" --output-dir "$2" \
            --sfm-tool colmap --matching-method exhaustive
        ;;
    models)
        [[ $# -eq 1 ]] || { usage >&2; exit 2; }
        found=0
        for model in "$1"/colmap/sparse/*; do
            has_model "$model" || continue
            echo "Model ${model##*/}"
            colmap model_analyzer --path "$model"
            found=1
        done
        [[ $found -eq 1 ]] || fail "No COLMAP models found under $1/colmap/sparse/"
        ;;
    train)
        [[ $# -eq 3 ]] || { usage >&2; exit 2; }
        [[ "$2" =~ ^[0-9]+$ ]] || fail "Pass the numeric model folder printed by 'models'."
        dataset=$(cd -- "$1" && pwd -P)
        model_path="colmap/sparse/$2"
        has_model "$dataset/$model_path" || fail "Model missing: $dataset/$model_path"
        [[ -d "$dataset/images" ]] || fail "Images missing: $dataset/images"
        ns-train splatfacto --data "$dataset" --experiment-name "$3" --vis tensorboard \
            colmap --colmap-path "$model_path"
        ;;
    export)
        [[ $# -eq 2 ]] || { usage >&2; exit 2; }
        [[ -s "$1" ]] || fail "Training config missing: $1"
        [[ ! -e "$2/splat.ply" ]] || fail "An export already exists at $2/splat.ply. Choose another folder."
        ns-export gaussian-splat --load-config "$1" --output-dir "$2"
        [[ -s "$2/splat.ply" ]] || fail "Check the export log. $2/splat.ply was not created."
        ls -lh "$2/splat.ply"
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac
