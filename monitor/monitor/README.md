# Redis Helpers — Quick Use

## 1) How to call the helper methods

~~~rust
// Imports (adjust paths to your project)
use kernel::accounts::VggAccount;
use crate::io_traits::redis::utils::RedisEntityType;
use crate::{get_redis_connection, cache_vgg_account, get_vgg_account, delete_vgg_account};

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Ensure REDIS_URL is set (e.g., redis://127.0.0.1:6379)
    let mut conn = get_redis_connection().await?;

    // Cache (SET with TTL 1200s)
    let acct = VggAccount { /* ... your fields ... */ };
    cache_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount, &acct).await?;

    // Get (Option<VggAccount>)
    if let Some(found) = get_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount).await? {
        println!("found = {:?}", found);
    }

    // Delete (idempotent)
    delete_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount).await?;
    Ok(())
}
~~~

---

## 2) What objects look like in Redis (visual)

- **Key format**: `"<TYPE>:<id>"` where TYPE = `"VGG_ACCOUNT"`
- **Example key**: `VGG_ACCOUNT:acct_123`
- **TTL**: `1200s` (20 minutes)
- **Stored value**: `bincode` bytes of `RedisEnvelope<T>`

Conceptual (decoded) value:
~~~text
RedisEnvelope<VggAccount> {
  entity_type: VGG_ACCOUNT,
  value: VggAccount { /* your fields */ }
}
~~~

Raw view you’ll see in Redis:
~~~text
Key: VGG_ACCOUNT:acct_123
Type: string
TTL: 1200
Value: <binary bincode bytes, opaque>
~~~

---

## 3) Before/After in Redis (visual)

### Before calling any helper
~~~text
redis> KEYS VGG_ACCOUNT:acct_123
(empty array)
redis> GET VGG_ACCOUNT:acct_123
(nil)
~~~

### After caching
(call)
~~~rust
cache_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount, &acct).await?;
~~~

(visual in Redis)
~~~text
redis> KEYS VGG_ACCOUNT:*
1) "VGG_ACCOUNT:acct_123"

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

### After getting
(call)
~~~rust
let got = get_vgg_account(&mut conn, "acct_123", RedisEntityType::VggAccount).await?;
~~~

(visual in Redis — note TTL decreases; GET does not refresh)
~~~text
redis> TTL VGG_ACCOUNT:acct_123
(integer) 1187
~~~

### After deleting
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
