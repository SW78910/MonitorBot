# Browser Microservice
This is our browser microservice which executes headless browser scripts.

## Commands
To set the PYTHONPATH, from the root of this repo please run `source ./scripts/set_pythonpath.sh`.

## Structural Notes
In our `./src/core/kameleo_core`, our `KameleoProfileService` wraps all the kameleo commands into `ClientStatusResponse` objects and then logs and returns them. Our `ScriptTaskManager` module does something similar. It calls the playwright runner, and logs and returns a `ScriptStatusResponse` object. However, one thing to note is that our `PlaywrightScriptRunner` module doesn't log or create these status objects. It just raises errors for the task manager to turn into an object and log.

Then in the endpoint, we log specifc endpoint errors such as a validation error, but generally leave the hardcode logging to core. 

The Kameleo SDK will raise automatically if the underlying api call returns a non 2xx code. When we have helper classes e.g. `PlaywrightScriptRunner` any helper methods we leave errors unhandled, and wrap caller code in a try/except to minimise need for error handling.

## Kameleo Auth
Kameleo auth is handled at the application level when you download Kameleo. You can download the GUI and login there, or download the CLI. 

Authentication requires starting the CLI with your Kameleo account credentials (email and password). This logs you into your account, validates your license, and starts the local API server (typically on http://localhost:5050).

On Windows you do this with the below -
1. `cd C:\Users\<YOUR_USERNAME>\AppData\Local\Programs\Kameleo`
2. `Kameleo.CLI.exe email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

On MacOS you can do the below instead - 
1. `cd /Applications/Kameleo.app/Contents/Resources/CLI/`
2. `./Kameleo.CLI email=<YOUR_EMAIL> password=<YOUR_PASSWORD>`

## Testing
So everything is unittested outside of the core Kameleo modules which use the Kameleo SDK. So the `KameleoProfileService` and `PlaywrightScriptRunner`, and our Playwright scripts we don't unittest. We just run integration tests on these. This could be changed in the future.

When testing our scripts, as a prerequisite they require a setup kameleo profile, and of course a pre-existing account. Checkout requires the profile previously be logged into. Also, if PRODUCTION=FALSE we run the scripts in headful mode, and don't do the final checkout in the case of the checkout script.

The tests require sensitive account info for the vgg account to be set in the env variables to run.

## Limitations
A list of things to improve - 
- We could unpack Kameleo errors into body, status before logging them. Currently we just log the `e`.
- In our finally block of our playwright runner, we currently just print. We could log here, if we raise it overwrites the previous error.

## Future to add
A list of things to add -
- Overriding accounts - further than just changing a proxy.
- Import/export.
- Get list of profiles.
- Check status endpoint/SDK wrapper - and poll this.
- Upgrade profile endpoint (browser version).
- Kernels, folders, cleaning a workspace (more Kameleo features).
- A script to generate sample Kameleo logs.
- We could add logging in into the checkout script. 
- We need to direct the logs better with Systemd.
- Add captcha logic to browser scripts

