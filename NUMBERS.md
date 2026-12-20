# Numbers to know

The figures you need to size a system out loud: how slow things are, how big things are, and how much downtime a "nine" allows. You don't need them exactly. You need to know that a disk seek takes 80,000 times as long as a read from memory, so that a design with ten of them per request sounds wrong to you straight away.

Every figure here is one of three kinds, and each section says which: **computed** (a test in this repo recalculates it), **quoted** (linked to its source) or **measured** (printed by a chapter's demo, which you can run).

## How slow things are

Quoted from Peter Norvig's [Teach Yourself Programming in Ten Years](https://norvig.com/21-days.html#answers), which lists approximate timings for a typical PC. The last column is computed: it stretches time so that one nanosecond lasts a second.

| Operation | Nanoseconds | If 1 ns were 1 second |
|---|---|---|
| Read from L1 cache | 0.5 | 0.5 seconds |
| Branch misprediction | 5 | 5 seconds |
| Read from L2 cache | 7 | 7 seconds |
| Lock or unlock a mutex | 25 | 25 seconds |
| Read from main memory | 100 | 1.7 minutes |
| Send 2 KB over a 1 Gbps network | 20,000 | 5.6 hours |
| Read 1 MB from memory, in order | 250,000 | 2.9 days |
| Disk seek (spinning disk) | 8,000,000 | 93 days |
| Read 1 MB from disk, in order (spinning disk) | 20,000,000 | 231 days |
| Packet from the US to Europe and back | 150,000,000 | 4.8 years |

**These are old numbers, and that matters.** They describe spinning disks and 1 Gbps networks. An ocean is as wide as ever, but storage has changed a lot. Use the list for the gaps between layers, and the next table for storage you'd rent today.

| Today, on AWS | What the docs say |
|---|---|
| One 16 KiB read or write, EBS io2 SSD volume | [Average under 500 microseconds](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volume-types.html) |
| One small object from S3 | [Roughly 100 to 200 milliseconds](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html) |
| Copying a write to another availability zone | [Single-digit milliseconds](https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html), with zones up to 60 miles (100 km) apart |

**What to take from it:**

- Reading 1 MB in order from that spinning disk takes 2.5 seeks' worth of time. Reading in order beats jumping around, which is why [write-ahead logs](11-write-ahead-log/) append.
- Trips to the database add up: 20 queries one after another at 1 ms each is 20 ms before any work is done. Batch them or run them at the same time.
- A cache in memory saves the trip to storage, but if it's on another machine you still pay for the network.

## The distance nobody can optimize

Computed. Light in glass fibre covers [about 200,000 km a second](https://hpbn.co/primer-on-latency-and-bandwidth/), so distance sets a floor on latency that no faster server can beat. These are straight lines over the globe; real cables are longer, and equipment on the way adds more.

| Route | Distance | Fastest possible round trip |
|---|---|---|
| London to Frankfurt | 638 km | 6 ms |
| New York to San Francisco | 4,129 km | 41 ms |
| Lagos to London | 5,012 km | 50 ms |
| New York to London | 5,570 km | 56 ms |
| London to Singapore | 10,848 km | 108 ms |
| New York to Sydney | 15,989 km | 160 ms |

A new HTTPS connection needs a few round trips before the first byte arrives, so multiply. This is why a [CDN](21-cdn-edge-caching/) helps even when your servers are fast, and why [synchronous replication](19-database-replication/) across an ocean makes every write slow.

## How big things are

Computed. Engineers estimate with powers of two, because each ten doublings is close to a thousand.

| Power | Exact value | About | In bytes |
|---|---|---|---|
| 2^10 | 1,024 | 1 thousand | 1 KB |
| 2^20 | 1,048,576 | 1 million | 1 MB |
| 2^30 | 1,073,741,824 | 1 billion | 1 GB |
| 2^32 | 4,294,967,296 | 4 billion | 4 GB |
| 2^40 | 1,099,511,627,776 | 1 trillion | 1 TB |
| 2^50 | 1,125,899,906,842,624 | 1 quadrillion | 1 PB |

The gap grows as you go up: 2% at a thousand, 10% at a trillion. That's fine for an estimate.

| Value | Size |
|---|---|
| A 64-bit integer, such as an ID or a timestamp | 8 bytes |
| A UUID stored as binary | 16 bytes |
| A UUID stored as text | 36 bytes |
| The letter "a" in UTF-8 | 1 byte |
| The letter "ẹ" in UTF-8 | 3 bytes |

Shortcuts worth memorizing:

- A million rows of 1 KB is 1 GB. A billion is 1 TB.
- A signed 32-bit ID runs out at 2,147,483,647, about 2.1 billion rows. Use 64 bits.
- 7 characters of letters and digits (62 symbols) make 3.5 trillion codes, enough for any [URL shortener](05-url-shortener/).

## From "a day" to "a second"

Computed. A day has 86,400 seconds. Call it 100,000 and the sum becomes moving a decimal point; [chapter 26](26-capacity-estimation/) measures what that shortcut costs.

| Requests per day | Per second, exactly | With the shortcut |
|---|---|---|
| 1 million | 12 | 10 |
| 10 million | 116 | 100 |
| 100 million | 1,157 | 1,000 |
| 1 billion | 11,574 | 10,000 |

That's the average. Traffic peaks, so double it before you size anything, until you have real measurements.

Moving data takes longer than people expect. Networks are sold in bits and files are measured in bytes, so divide by 8. At full speed, with nothing else on the line:

| Move this much | At 1 Gbps (125 MB/s) | At 10 Gbps (1,250 MB/s) |
|---|---|---|
| 1 GB | 8 seconds | 0.8 seconds |
| 1 TB | 2.2 hours | 13 minutes |
| 100 TB | 9.3 days | 22 hours |

So "we'll just copy the data to the new shard" can be a week's work. Plan for the old shard to keep serving meanwhile.

## What a nine is worth

Computed, and matching the [availability table](https://sre.google/sre-book/availability-table/) in Google's SRE book. Time you can be down and still meet the target:

| Availability | Per year | Per 30 days | Per day |
|---|---|---|---|
| 99% | 3.65 days | 7.2 hours | 14.4 minutes |
| 99.5% | 1.83 days | 3.6 hours | 7.2 minutes |
| 99.9% | 8.76 hours | 43.2 minutes | 1.44 minutes |
| 99.95% | 4.38 hours | 21.6 minutes | 43.2 seconds |
| 99.99% | 52.6 minutes | 4.32 minutes | 8.64 seconds |
| 99.999% | 5.26 minutes | 25.9 seconds | 0.864 seconds |

At 99.99% you get 4.32 minutes a month. A person can't be woken, log in and fix something in that time, so recovery has to be automatic.

**Needing every part multiplies availability down.** If a request needs all of several services, each available 99.9% of the time:

| Services needed | Availability together | Down per year |
|---|---|---|
| 1 | 99.9% | 8.76 hours |
| 3 | 99.7% | 26.3 hours |
| 5 | 99.5% | 43.7 hours |
| 10 | 99.0% | 87.2 hours |

**Needing any one copy multiplies downtime down.** If one working copy is enough, and each copy is available 99% of the time:

| Copies | Availability together | Down per year |
|---|---|---|
| 1 | 99% | 3.65 days |
| 2 | 99.99% | 52.6 minutes |
| 3 | 99.9999% | 31.5 seconds |

The second table is only true if copies fail **independently**. Copies that share a rack, a config file or a bad deploy fail together, and then the third copy buys you nothing. Say that in an interview; it's the part most people leave out. And give optional services a fallback: one the request can do without ([circuit breakers](07-circuit-breaker/)) drops out of the first table.

## Measured in this repo

Measured. Each number in bold is printed by that chapter's demo. They come from small simulations, so quote the effect ("random keys cost a B-tree far more writes"), not the decimal places.

| What happens | Number | Chapter |
|---|---|---|
| Keys that move when a 5th server joins, `hash % N` against a hash ring | **79.6%** against **16.6%** | [03](03-consistent-hashing/) |
| Requests served by a cache holding 1% of the keys, with skewed traffic | **20.8%** | [02](02-lru-cache/) |
| Memory for a Bloom filter that's wrong 1% of the time | **9.6** bits per key | [08](08-bloom-filter/) |
| Time in the system on one worker that's 50% and 95% busy | **2.0x** and **15.8x** the work itself | [26](26-capacity-estimation/) |
| Disk pages to find one row of 50,000, without and with an index | **1,000** and **4** | [27](27-database-indexes/) |
| Pages a B-tree writes for 50,000 inserts, random against increasing IDs | **34,106** against **1,019** | [27](27-database-indexes/) |

## Check it

```bash
python -m unittest tests.test_numbers
```

[That test](tests/test_numbers.py) recalculates every computed table on this page, and looks up every measured number in its chapter's demo output. Change one of those figures and it fails. The quoted ones it can't check, so each links to its source.
