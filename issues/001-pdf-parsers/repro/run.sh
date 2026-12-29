#!/bin/sh
set -eu
cd "$(dirname "$0")"
sh mineru/run.sh
sh markitdown/run.sh
