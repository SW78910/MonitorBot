# Cheatsheet
This is an overall cheatsheet which condenses the most important info from the other readmes into a simple to read complete guide to running and maintaining this bot. 

## Setup
1. We first need to create profiles. See the setup readme for details on commands. But basically profile creation is where we populate `./browser_microservice/scripts/python_scripts/kameleo/tmp_script_files` and run the create profile script.

2. We then have utils scripts available, and if we hit clean workspace we need to ensure we update`./files/active/vgg_accounts.json` as the browser profiles being wiped affects these files. That being said, `./files/active/isp_profile_proxies_active.txt` and `./files/active/browser_profiles.json` are wiped automatically.

3. We also have the login script, which is of course scheduled by crohn jobs. Before the login script runs `./files/active/vgg_accounts.json` must be populated as it will login those accounts. The login script will then overwrite the last logged in time of those accounts if successful. It will also append onto `./files/active/isp_profile_proxies_active.txt`.

## File management
See `./monitor/dal/files/test_files` for how our active files should look. When we need to detect whether to bin stuff manually the only real way to do this is via logs.

`monitored_vgg_events.json` is something we need to completely self manage. 

We create accounts manually and enter them into `vgg_accounts.json` and `vgg_accounts_index.json` ourself. When we create browser profiles it'll write to the `browser_profiles.json` for us. We do need to go through and update the profile uuid fields for all our vgg accounts though. And maintain this if we bin a profile in the future.

If we do decide to bin a profile, vgg account, or a proxy, that's where we update the `./files/context` files. `isp_proxy_list_unclipped` contains any proxies we have full stop except binned ones. It contains test proxies, active proxies, proxies from different providers signposted clearly with comments. 

When binning we also have to manually remove an entry from our active browser profile file, vgg accounts/index file and our isp profile proxies active file.

Lastly, we need to manually self manage monitor proxies. We need to populate the `./isp_monitor_proxies_active.json` file ourselves, and the index file too. These proxies must be full **http** urls. We can put as many monitor ISPs here as we want, they'll get allocated randomnly across the events to monitor, even if there's less proxies than monitored events. Then in terms of when a monitor proxy is rotated and needs to be binned, the only way to check that is via logs really.

The only difference with this idea of manually managing browser profiles and the active isp proxies file is when you clean the workspace both these get wiped for you.

## Proxy Formats
As mentioned for monitor proxies use oxylabs ISPs in full http format. 

For browser profile proxies, use oxylabs ISPs in the schemaless format - `<HOST>:<PORT>:<USERNAME>:<PASSWORD>`. However, http and https formats for oxylabs ISPs are also supported.

## Env
See the readmes for the required env. For the python MS the config defaults are generally fine, although we need MLX_EMAIL and MLX_PASSWORD when using multilogin. Also when testing we need to set test env vars.

For the setup scripts, the config defaults will be fine. 

For the rust, we need full env setup - see the readme for details there.

## Logs and Commission
We log to different folders within the `./logs` directory. We have one folder for each of our apps (setup scripts, browser microservice and rust monitor). And we simply log to the folder for each app.

Then in terms of filtering those logs, we just write to file the same log level as we write to stdout. This is set by the `LOG_LEVEL` env variable. We could look to make this filtering system more refined in the future.