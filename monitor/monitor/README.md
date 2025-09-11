# Monitor
This is our core Rust monitor service. It houses all the rust code to monitor events.

## Worker Thrad Notes
On my linux desktop, with 14 cores, 20 threads, around 64 worker threads is a solid choice. On the mac m2 with 8 cores/8 threads it's better to use 16-24 worker threads. 

## Testing Notes
I've tried to make testing a balance. Here's what that means.
- I didn't unittest the I/O transactions. These are hard to unittest without excessive mocking. We'll rely on integration tests and the power of Rust's compiler here.
- We also didn't unittest the actors themelves. We unittested all logic they called, but decided to rely on Rust's compiler and my knowledge of async there. Maybe this will change in future.
- When we use the `integration-testing` feature we can run integration tests, which are in the `src/integration_tests` module. These tests are just separate because it reduces file bloat. Our unittests on each file already used trait dependency injection to test thoroughly. Currently, these integration tests just test the trait wrapped IO functions - such as the monitor request, the python MS checkout request, or the redis transactions. This does require some integration testing env variables to be set (see root README for env setup and running tests).
- We test the HTML parsing with replica test HTML/JSON files.

## Logging Notes
- Our root modules like dal, html parser, io traits etc. - they don't log just bubble errors.
- We then log in the core monitor task logic, and the actor system. 
- Our logs will be error level for NS errors, and either info or debug level for other logs depending on how important that log is. That way we can set the LOG_LEVEL threshold by env variables when running the server. So we can filter/include debug logs as desired.

## Other Lims and Notes
- Firstly, when doing the stucts, we didn't do in depth pydantic level typing/validation. We generally just used "String". This is intentional, we're already building detailed types in the python MS, no need to do it here.
- We also don't delete items from the redis cache. We could do this, but for now we're just deciding to rely on the 20m auto-deletion setting.
- We introduced the NanoserviceErrorStatus `WreqRequestError` type. Any monitor ping error will register as this, and when it bubbles up to our actor after a threshold we rotate the proxy/wreq client.
- Our SNAPSHOT panics with an init error, which should bubble up. This is desired.

## Performance
Assumptions - Good broadband (100+ Mbps), low-latency connection to external sites/microservices (50-200ms round-trip latency). 300KB download adds negligible time (~0.02s at 100Mbps). Redis is assumed to be local (<1ms per op) - if remote add 5-10ms total.

The monitor logic is quite heavy, so it may feel at first glance that this is excessive to do on every ping. 
- The wreq request fetches around 300KB HTML. This estiamtes 300-800ms. Avg 500ms.
- Then to parse 300KB HTML will be around 2-10ms. 
- The rest of the `monitor_task_logic` file until the python MS call will take 5-25ms depending on number of Redis operations.

## Future Improvements
- It would be good to add better testing of the actor system, and proper integration tests there. 
- Ability to add more monitor quantities without overburdening URLs?
- The snapshot helpers should be made into traits really. 

## Redis Quick Guide 
### What objects look like in Redis (visual)

- **Key format**: `"<TYPE>:<id>"` where TYPE = `"VGG_ACCOUNT"`
- **Example key**: `VGG_ACCOUNT:acct_123`
- **TTL**: `1200s` (20 minutes)
- **Stored value**: `bincode` bytes of `RedisEnvelope<T>`

Conceptual (decoded) value -
~~~text
RedisEnvelope<VggAccount> {
  entity_type: VGG_ACCOUNT,
  value: VggAccount { /* your fields */ }
}
~~~

Raw view you’ll see in Redis -
~~~text
Key: VGG_ACCOUNT:acct_123
Type: string
TTL: 1200
Value: <binary bincode bytes, opaque>
~~~

### Before/After in Redis (visual)
#### Before calling any helper
~~~text
redis> KEYS VGG_ACCOUNT:acct_123
(empty array)
redis> GET VGG_ACCOUNT:acct_123
(nil)
~~~

#### After caching
(call)
~~~rust
cache_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount, &acct).await?;
~~~

(visual in Redis)
~~~text
redis> KEYS VGG_ACCOUNT:*
"VGG_ACCOUNT:acct_123"

redis> TYPE VGG_ACCOUNT:acct_123
string

redis> TTL VGG_ACCOUNT:acct_123
(integer) 1200

redis> GET VGG_ACCOUNT:acct_123
"\x92\x01\xab..."   # bincode bytes (opaque)
~~~

Conceptual shape after caching:
~~~text
VGG_ACCOUNT:acct_123 -> RedisEnvelope {
  entity_type: "VGG_ACCOUNT",
  value: VggAccount { /* ... */ }
}
~~~

#### After getting
(call)
~~~rust
let got = get_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount).await?;
~~~

(visual in Redis — note TTL decreases; GET does not refresh)
~~~text
redis> TTL VGG_ACCOUNT:acct_123
(integer) 1187
~~~

#### After deleting
(call)
~~~rust
delete_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount).await?;
~~~

(visual in Redis)
~~~text
redis> EXISTS VGG_ACCOUNT:acct_123
(integer) 0
redis> GET VGG_ACCOUNT:acct_123
(nil)
~~~
