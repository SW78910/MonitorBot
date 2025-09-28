# Cheatsheet
This is an overall cheatsheet which condenses the most important info from the other readmes into a simple to read complete guide to running and maintaining this bot. 

## Setup
1. We first need to create profiles. See the setup readme for details on commands. But basically profile creation is where we populate `./browser_microservice/scripts/python_scripts/kameleo/tmp_script_files` and run the create profile script.

2. We then have utils scripts available, and if we hit clean workspace we need to ensure we update `./files/active/browser_profiles.json` and `./files/active/vgg_accounts.json` and `./files/active/isp_profile_proxies_active.txt` as the browser profiles being wiped affects these files.

3. We also have the login script, which is of course scheduled by crohn jobs. Before the login script runs `./files/active/vgg_accounts.json` must be populated as it will login those accounts. The login script will then overwrite the last logged in time of those accounts if successful. It will also append onto `./files/active/isp_profile_proxies_active.txt`.

## File management
See `./monitor/dal/files/test_files` for how our active files should look. When we need to detect whether to bin stuff manually the only real way to do this is via logs.

`monitored_vgg_events.json` is something we need to completely self manage. 

We create accounts manually and enter them into `vgg_accounts.json` and `vgg_accounts_index.json` ourself. When we create browser profiles it'll write to the `browser_profiles.json` for us. We do need to go through and update the profile uuid fields for all our vgg accounts though. And maintain this if we bin a profile in the future.

If we do decide to bin a profile, vgg account, or a proxy, that's where we update the `./files/context` files. `isp_proxy_list_unclipped` contains any proxies we have full stop except binned ones. It contains test proxies, active proxies, proxies from different providers signposted clearly with comments. 

When binning we also have to manually remove an entry from our active browser profile file, vgg accounts/index file and our isp profile proxies active file.

Lastly, we need to manually self manage monitor proxies. We need to populate the `./isp_monitor_proxies_active.json` file ourselves, and the index file too. These proxies must be full **http** urls. Then in terms of when a monitor proxy is rotated and needs to be binned, the only way to check that is via logs really.

## Env
See the readmes for the required env. For the python MS the config defaults are generally fine, although we need MLX_EMAIL and MLX_PASSWORD when using multilogin. Also when testing we need to set test env vars.

For the setup scripts, the config defaults will be fine. 

For the rust, we need full env setup - see the readme for details there.

## Logs and Commission
TO DO