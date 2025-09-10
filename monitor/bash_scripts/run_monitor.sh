#!/usr/bin/env bash
# navigate to directory
SCRIPTPATH="$( cd "$(dirname "$0")" ; pwd -P )"
cd $SCRIPTPATH
cd ..

export $(cat .env | xargs)
RUST_LOG="monitor=$LOG_LEVEL" cargo run -p monitor