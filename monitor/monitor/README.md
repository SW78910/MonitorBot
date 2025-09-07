## Redis helpers — quick guide

This section documents how our Redis helpers store and retrieve `VggAccount` records, what’s actually written to Redis, and how to call the three helper methods based on the current state of Redis.

---

### Key & payload format

- **Key:** `VGG_ACCOUNT:<kameleo_profile_uuid>`
- **Value:** **binary** (`bincode`) of an envelope that includes a type tag and the struct.
- **TTL:** **1200 seconds** (20 minutes) via `SET ... EX 1200`.

> Although we store a binary blob, here’s the **conceptual** JSON shape of what’s inside the bytes:

```json
{
  "entity_type": "VGG_ACCOUNT",
  "value": {
    "kameleo_profile_uuid": "9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50",
    "email": "alice@example.com",
    "password": "••••••••",
    "last_four_digits_cc": 1234,
    "cvv": 123
  }
}
```

---

### `redis-cli` snapshots

```bash
# After caching (value is binary; expect gibberish)
GET VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> "<binary bincode envelope bytes>"

# Check remaining TTL (seconds)
TTL VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> (integer) 1197

# Not found
GET VGG_ACCOUNT:does-not-exist
# -> (nil)

# Delete (returns number of keys removed)
DEL VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> (integer) 1
```

---

## Using the helpers

Each helper is implemented via `#[io_transaction(IoDescriptor, ...)]` and called through its **trait**.  
All three functions **take a connection**: `&mut redis::aio::ConnectionManager`.

> Required features: `redis = { features = ["aio", "tokio-comp", "connection-manager"] }`

### Imports

```rust
use crate::io_traits::trait_definitions::{
    GetRedisConnection,  // to open a connection once
    CacheVggAccount,
    GetVggAccount,
    DeleteVggAccount,
};
use crate::io_traits::redis::utils::RedisEntityType;
use kernel::accounts::VggAccount;
use kernel::utils::errors::NanoServiceError;
```

### 0) Open a connection

```rust
// Get a Redis connection manager
let mut conn = GetRedisConnection::get_redis_connection().await?;
```

---

### A) Cache **miss** → create & cache

**Redis state (before):**
```bash
GET VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> (nil)
```

**Rust:**
```rust
let key = "9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50";
let ty  = RedisEntityType::VggAccount;

let account = VggAccount {
    kameleo_profile_uuid: key.to_string(),
    email: "alice@example.com".into(),
    password: "secret".into(),
    last_four_digits_cc: 1234,
    cvv: 123,
};

// Optional check (miss)
let existing = GetVggAccount::get_vgg_account(&mut conn, key, ty).await?;
if existing.is_none() {
    CacheVggAccount::cache_vgg_account(&mut conn, key, ty, &account).await?;
}
```

**What is written to Redis:**
```text
SET VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50 <binary bincode envelope bytes> EX 1200
```

---

### B) Cache **hit** → read (and use)

**Redis state (before):**
```bash
GET VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> "<binary bincode envelope bytes>"
TTL VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> (integer) 873
```

**Rust:**
```rust
let key = "9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50";
let ty  = RedisEntityType::VggAccount;

if let Some(acc) = GetVggAccount::get_vgg_account(&mut conn, key, ty).await? {
    // Use `acc` (already validated for type, decoded from binary)
    // e.g., log or operate with fields:
    // println!("Loaded email: {}", acc.email);
} else {
    // Not present (expired or never cached)
}
```

**What is read from Redis:**
```text
GET VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> <binary bincode envelope bytes>  (decoded by helper)
```

---

### C) Delete (idempotent)

**Redis state (before):**
```bash
GET VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> "<binary bincode envelope bytes>"
```

**Rust:**
```rust
let key = "9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50";
let ty  = RedisEntityType::VggAccount;

DeleteVggAccount::delete_vgg_account(&mut conn, key, ty).await?;
// Safe to call again; it will simply be a no-op on the Redis side.
```

**What is deleted from Redis:**
```text
DEL VGG_ACCOUNT:9f3a3b1e-2c3d-4e5f-8123-0b1c2d3e4f50
# -> (integer) 1  (or 0 if it didn’t exist)
```
