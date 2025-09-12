#!/usr/bin/env bash
# navigate to directory
SCRIPTPATH="$( cd "$(dirname "$0")" ; pwd -P )"
cd $SCRIPTPATH
cd ..

export $(cat .env | xargs)
RUST_LOG="monitor=trace" cargo test --features integration-test-long-running -- --nocapture