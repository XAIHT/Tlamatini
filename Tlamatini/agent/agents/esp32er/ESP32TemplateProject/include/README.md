# `include/` — project header files

> Latest released version: **[v2.5.2](../../../../../../docs/changes/2027-01-01-v2.5.2.md)**.


Put your own `.h` / `.hpp` files here. PlatformIO adds this directory to the
compiler's include path automatically, so a header placed here is reachable as:

```cpp
#include "MyHeader.h"
```

from anywhere in `src/`.

Use this for headers that belong to **this project**. Reusable code meant to be
shared between projects belongs in `lib/` instead (see `lib/README.md`).
