# Browser Microservice
This is our browser microservice which executes headless browser scripts.

## Commands
To set the PYTHONPATH, from the root of this repo please run `source ./scripts/set_pythonpath.sh`.

## Structural Notes
In our `./src/core/kameleo_core`, our `KameleoProfileService` wraps all the kameleo commands into `ClientStatusResponse` objects and then logs and returns them. Our `ScriptTaskManager` module does something similar. It calls the playwright runner, and logs and returns a `ScriptStatusResponse` object. However, one thing to note is that our `PlaywrightScriptRunner` module doesn't log or create these status objects. It just raises errors for the task manager to turn into an object and log.

Then in the endpoint, we log specifc endpoint errors such as a validation error, but generally leave the hardcode logging to core. 

The Kameleo SDK will raise automatically if the underlying api call returns a non 2xx code. When we have helper classes e.g. `PlaywrightScriptRunner` any helper methods we leave errors unhandled, and wrap caller code in a try/except to minimise need for error handling.

## Testing
So everything is unittested outside of the core Kameleo modules which use the Kameleo SDK. So the `KameleoProfileService` and `PlaywrightScriptRunner`, and our Playwright scripts we don't unittest. We just run integration tests on these. This could be changed in the future.

## Limitations
A list of things to improve - 
- We could unpack Kameleo errors into body, status before logging them. Currently we just log the `e`.
- We need to direct the logs better with Systemd.
- In our finally block of our playwright runner, we currently just print. We could log here, if we raise it overwrites the previous error.
- Could have playwright scripts return a success message and return that in endpoint?

## Future to add
A list of things to add -
- Overriding accounts - further than just changing a proxy.
- Import/export.
- Get list of profiles.
- Check status endpoint/SDK wrapper - and poll this.
- Upgrade profile endpoint (browser version).
- Kernels, folders, cleaning a workspace (more Kameleo features).
- A script to generate sample Kameleo logs.
