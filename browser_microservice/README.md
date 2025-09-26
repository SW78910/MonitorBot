# Browser Microservice
This is our browser microservice which executes headless browser scripts. This README details structural notes, limitations, and general thoughts. 

## Structural Notes
### Code Structure
In our `browser_microservice/src/core/kameleo_core`, our `KameleoProfileService` wraps all the kameleo commands into `ClientStatusResponse` objects and then logs and returns them. Our `ScriptTaskManager` module does something similar. It calls both the playwright runners, and logs and returns a `ScriptStatusResponse` object. However, one thing to note is that our `PlaywrightScriptRunner` module doesn't log or create these status objects. It just raises errors for the task manager to turn into an object and log.

So `ScriptStatusResponse` and `ClientStatusResponse` hold logs and don't really change loads. Different browser types will use this similarly. Same with the model mapper. Our model mapper just relys on the callers (endpoints) - for script type and headless browser type. 

Then in the endpoint, we log specifc endpoint errors such as a validation error, but generally leave the hardcode logging to core. 

The Kameleo SDK will raise automatically if the underlying api call returns a non 2xx code. When we have helper classes e.g. `PlaywrightScriptRunner` any helper methods we leave errors unhandled, and wrap caller code in a try/except to minimise need for error handling.

### Script Endpoint Bodys
One thing is that all our schemas take in str(ints). We like to have all script input info as a string. The other thing is that when calling with a listing, we expect to call with URL params so we can navigate to a page where a given listing ID is present.

### Fingerprint Search
For kameleo ensure fingerprint search params contain only singular strings - no command separated lists. Also ensure on both kameleo and MLX that your os type matches the actual os of the laptop running the profiles.

## Production and Testing Notes
### General
So everything is unittested outside of the core Kameleo modules which use the Kameleo SDK. So the `KameleoProfileService` and `PlaywrightScriptRunner`, and our Playwright scripts we don't unittest. We just run integration tests on these. This could be changed in the future.

### Integration Testing
- Tests assume a server is already running at `http://127.0.0.1:5004` (don’t POST to `0.0.0.0`).
- wE use a shared `requests.Session` with separate timeouts and a long read window, e.g. `timeout=(5, 300)` (5s connect, 5m read).
- In the future we can switch tests to a tiny in-process WSGI (Werkzeug `make_server`) if we want the server lifecycle managed entirely by the test harness.

### Production Notes
- Serve Flask with a real WSGI server (e.g. Gunicorn); don’t use `app.run()` in prod.
- Set the Gunicorn worker timeout above your worst-case runtime, e.g.  
  `gunicorn app:app --workers 2 --threads 8 --timeout 600 --bind 0.0.0.0:5004`
- If you sit behind a proxy/load balancer, raise its upstream/idle read timeout or stream periodic bytes (heartbeat) to keep the connection alive.
- Preferably - offload long work to a queue and return 202 Accepted with a `task_id`, then poll a status endpoint.

## Limitations
### To Improve and add
- In our finally block of our playwright runner (both ones), we currently just print. We could log here, if we raise it overwrites the previous error. So we need a solution to this.
- Logging in into checkout script.

