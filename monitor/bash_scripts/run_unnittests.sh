#!/usr/bin/env bash
# navigate to directory
SCRIPTPATH="$( cd "$(dirname "$0")" ; pwd -P )"
cd $SCRIPTPATH
cd ..

export $(cat .env | xargs)
RUST_LOG=my_crate=trace cargo test -- --nocapture