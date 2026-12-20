# Signal methodology (English translation)

> Translation of METHODOLOGY.md for convenience. The Hungarian original (served at /methodology) is the authoritative
> text: its SHA-256 is in every daily fingerprint and is timestamped on Bitcoin. This translation is not
> fingerprinted. If the two differ, the Hungarian text applies.
>
> translation-of-sha256: 27d29ac3321daa63e2e74a311e55973e91b47b679161430d55bc25fcba5d995c

Version: 2.5.0 (risk flag: r1; data products: p1, p2, p3)
Fixed: 2026-12-18, with the owner's approval (in force: 2027-01-05, from that day's daily run; until then the 2.4.2 rules apply)

This file fixes the exact rules of the signal. The daily fingerprint (data/fingerprints) contains the SHA-256 of
this file every day, and the Bitcoin timestamp proves that too. This makes it provable that a rule was fixed before
the result, not adjusted afterwards. The content does not have to be public for the fingerprint to prove this:
anyone can later check whether the published text is identical to the fixed one.

## Versioning rules

- **Major version (X.0.0):** what the signal means changes (new component, threshold, the rule of the tiers). The old
  and the new track record must not be combined; effectiveness is shown per version.
- **Minor version (1.X.0):** coverage grows, the meaning of the signal is unchanged (new protocol, new measured holder
  path, new field).
- **Patch (1.0.X):** bug fix. If it changes a previously published value, the change log says so openly.
- Changes only point forward: a rule must be written here BEFORE it goes live, with the new version number and the
  date it takes effect. Adjusting to past results is forbidden.
- A new component may only make an effectiveness claim after its own live period; its backtested result is labelled
  "past test".
- With a major version the old version runs in parallel for a transition period (after the x402 launch).
- **Separate output (from 2.2.0):** a new output separate from the existing signal (e.g. a risk flag) gets its own
  sequence number (r1, r2, …) and its own track record; it does not affect the version or the track record of the
  existing signal. If a new element changes the selection or the tier of the existing signal, that is still a major
  version.
- **A price increase (from 2.2.0)** is only POSSIBLE if BOTH conditions are met – meeting them allows an increase, it
  does not require one:
  (1) **Demand:** at least **100 returning paying addresses** in the previous 30 days. Returning paying address = an
      address from which payments arrived at the receiving address on at least two different UTC days in the previous
      30 days (x402: the sender of the USDC transfer), measured on-chain. Not counted: own and test addresses. An
      address is not necessarily one agent; the measurable quantity is the address.
  (2) **Evidence:** a B or A verdict on the LIVE track record for the tier concerned, OR materially wider coverage (a
      new minor version that raises the daily median of priced tokens by at least 10%, or a new chain).
  An increase is announced at least 30 days in advance (`price_change_notice` field in every response), with the
  reason; the list of counted addresses is public at the announcement. Price decreases at any time, without notice.
  Layering remains the alternative (the basic data stays cheap).

## Rules of the current version (2.5.0)

The 2.5.0 rules are in force from 2027-01-05. Parts marked "(from 2.5.0)" apply from that day; until then the other –
2.4.2 – rules apply. Published data states the version in force on the day (`methodology_version`).

### Measurement
- Measured chains (only these): Ethereum. Source: own Alchemy endpoint, public endpoints as fallback.
- Every day, on a fixed block (~03:40 UTC), we measure the token QUANTITIES of 11 protocols (Aave v3, SparkLend,
  Compound v3, Morpho Blue, Uniswap v4, Lido, Rocket Pool, ether.fi, Ethena, Sky, Maple), and (from 2.5.0) of three
  more: Curve, Fluid, Railgun – 14 in total. Every number is the protocol's part on Ethereum mainnet; the part on other
  chains is not measured, and a move between chains shows here as an outflow or an inflow.
- (from 2.5.0) **Daily price:** an asset's on-chain measured price on a given UTC day (an error-free row of the daily
  price file); it exists even if the quality gate did not let that day be published.
- (from 2.5.0) **Curve:** (1) DEX pools from Curve's own on-chain registry (MetaRegistry
  0xF98B45FA17DE75FB1aD0e7aFD971b0ca00e379fC; its address is read back every day from Curve's AddressProvider
  (0x5ffe7FB82894076ECB99A30D6A32e969e6e35E98) – if it differs, the protocol is not measured that day), with the
  balance from the pool's own accounting; (2) the crvUSD markets (factory 0xC9332fdCB1C491Dcc683bAe86Fe3cb70360738BC)
  and the LlamaLend v1 markets (factory 0xeA6876DDE9e3467564acBeE1Ed5bac88783205E0): the collateral token balance in
  the market's AMM. Summed per asset, metric `held`. Only native ETH and members of the asset register count (see
  below); Curve's own tokens (CRV, crvUSD) and LP shares never – crvUSD is money issued by the protocol itself, not
  outside capital. If more than 10 pools are unreadable, or a market row is unreadable, the protocol is not measured
  that day. Sanity guard: an asset's quantity in Curve cannot exceed the asset's total supply – otherwise that asset
  is "not measured" that day. Every day we check that the last pool of each of the five pool factories (StableSwap-NG,
  TwoCrypto-NG, TriCrypto-NG, Stable Factory, Crypto Factory) is in the registry; if not, the quality gate warns.
  Limit: LlamaLend v2 markets are not measured.
- (from 2.5.0) **Fluid:** the DAO-listed tokens of the Liquidity contract (0x52Aa899454998Be5b000Ad077a46Bbe360F4e497;
  native ETH included; the list is read from the contract's storage). The metric is the deposit (`supplied`): the
  contract's stored deposit (the interest-bearing part × the stored supply exchange price + the interest-free part).
  FLUID itself does not count. So a change in borrowing does not look like a capital movement. Reconciliation guard
  per token: |the contract's actual balance − (deposit − borrowing)| ≤ 2% × max(deposit, balance). Exception ("dust"):
  with no borrowing, if the actual balance is at least the deposit and the surplus, at the last daily price before the
  measured day, is at most 5,000 USD, the deposit is measured; without a price the exception does not apply. If the
  guard fails, that token is "not measured" that day.
- (from 2.5.0) **Railgun:** the balance of the shielded contract (0xFA7093CDD9EE6932B4eb2c9e1cde7CE00B1FA4b9) in the
  shared asset list (WETH, USDC, USDT, DAI, USDS, WBTC, cbBTC, wstETH, weETH, USDe, sUSDe). Native ETH and RAIL are
  not part of it.
- (from 2.5.0) **Per-asset "not measured":** if a measurer cannot measure an asset without error (Fluid's
  reconciliation guard, Curve's sanity guard), or an asset measured on an earlier measured day (at most 7 days ago) is
  missing from today's measurement, that asset is a "not measured" row that day (with the reason) and is left out of
  the inflow (from the base and from today). If the not-measured assets make up at least 5% of the protocol's priced
  value, or this cannot be established, the protocol is not measured that day – the quality gate then stops, the daily
  publication is skipped and the previous day's data stays. For the share, measured assets count with today's
  quantity, not-measured ones with their last measured quantity of at most 7 days (if there is none, the actual
  balance read by the measurer; if there is none either, the older last measured quantity), all at the last daily
  price before the measured day.
- (from 2.5.0) **Asset register** (`data/asset_register.csv`) for permissionless pool protocols (today: Curve), where
  anyone can create a pool with any coin: only native ETH, the shared asset list and assets added to the register with
  evidence count. Adding an asset needs: a named issuer, the issuer's own source, the address verbatim in the evidence
  document, approver and approval date; it cannot be the protocol's own token, an LP share or a signal token. Initial
  entries (approved 2026-12-06): stETH, DOLA, frxUSD, BOLD, fxUSD, USDf, ZCHF.
- (from 2.5.0) **Daily depth condition** for permissionless pool protocols: an asset counts in the inflow only on a day
  when its price is by definition, a 1:1 conversion, a protocol rate or a vault rate (and its underlying also meets this
  condition), or a market price from our own pools (time-weighted average / sampling) with at least medium (≥ 10,000 USD)
  ±2% depth. The Curve oracle price does not count here (an asset in Curve is not valued with Curve's own price).
  Otherwise it is left out as unpriced that day – from the base and from today, so it does not bias the direction.
- Prices (2.1.0): on-chain measured price, per window (6 hours, 2 hours, 1 hour, 30 minutes; the longest one that at
  least half of the candidate liquidity can provide). Sources:
  (a) Uniswap v3 built-in time average; Uniswap v2, SushiSwap and (from 2.2.0) ShibaSwap aggregated price (ShibaSwap
      factory 0x115934131916C8b277DD010Ee02de363c09d037c, verified on-chain 2026-11-02);
  (a2) (from 2.2.0) Aero concentrated-liquidity (CL) pools: factory 0xf4fd2e6c5b60c5b365cd1b96dd6245e6d60414c2
      (verified on-chain 2026-11-02); as with v3, pools are queried from the factory per token pair
      (`getPool(a, b, tickSpacing)`), for every tickSpacing value enabled by the factory at the measurement block
      (`tickSpacings()`); a pool is identified by the token pair and the tickSpacing; price from the built-in time
      average (`observe`, identical to v3, with the same sampled completion), depth from the active liquidity,
      crossing tick boundaries (liquidity staked in the gauge is part of it); fee filter: the pool's current fee
      (`fee()`) ≤ 1%;
  (b) Uniswap v4: only pools WITHOUT a hook (a hook can implement its own pricing); pools come from a registry built
      from the PoolManager's creation (Initialize) events (data/pool_registry.csv), only those created at least
      1,800 blocks (6 hours) before the measurement, and (stated from 2.4.1) with a fee of at most 1%.
      (from 2.5.0) If an asset to be priced does not yet have its v4 history fully scanned (a new asset: the register
      back-fills its whole history, which can take several days), the asset is "not measured" that day, with no fallback
      price, and a v4 pool it shares counts towards no other asset's price or depth either – so the price does not
      depend on how far the scan has got. The backtest prices only with full coverage: for every day, the register has
      every asset scanned up to that day's block, otherwise the day is not included;
  (c) sampled time average where there is no built-in one (v4), or it does not reach back for all four windows (v3,
      few stored observations): the last 6 hours are split into 48 equal slices, one block is drawn per slice from
      the hash of the measurement block, and per window the MEDIAN of the sampled prices is the price. (Exactly, from
      2.4.1, so anyone can recompute it:) B = the measurement block, i = 0…47; slice i: [B − 1,800 + 1 + ⌊i · 1,800 / 48⌋,
      B − 1,800 + ⌊(i + 1) · 1,800 / 48⌋]; the block within the slice: the lower bound + (the first 8 bytes of
      SHA-256(the 32-byte hash of block B ‖ i as 4 bytes, big-endian) as a big-endian integer) mod the slice length
      (the number of blocks between the two bounds). Samples per window: 6 hours: 48, 2 hours: 16, 1 hour: 8,
      30 minutes: 4. A window is only valid if at
      least 75% of its samples are present. The sample does not override the built-in time average.
  Common filters for every pool: ±2% active depth of at least $500 per pool and $1,000 per token; the price of a pool
  last traded more than 12 hours ago cannot be used (in v4: if its price has not changed for 12 hours); a pool that
  deviates by more than 3% from the liquidity-weighted median drops out; if the remaining pools do not provide 2/3 of
  the liquidity, there is no price.
  Liquidity grade: strong (≥ $50k ±2% depth) / medium (≥ $10k) / weak. (From 2.4.0) The grade and the published ±2%
  capacity come from the token's TOTAL depth: the depth of its price pools + the contribution of its supplementary pools.
  Supplementary pool: a pool of the token on the DEXes above (Uniswap v3, Aero CL, Uniswap v2, SushiSwap, ShibaSwap, v4
  without hooks) whose other side is also a token on our list; both tokens are priced that day from our own pools (time
  average or sampling – not a rate, vault, 1:1, Curve or definition); neither side is a quote (USDC, USDT, WETH / native
  ETH, DAI, USDS – their pairs are the other token's price pools); and the pool is not used in the token's price (a token
  priced in round 2 has its cross-quote pool in its price, so for that token it is not supplementary). Filters: fee ≤ 1%;
  v4: without hooks, existing for at least 1,800 blocks; active – its price (sqrtPrice) changed within 12 hours (v2: the
  reserves were updated within 12 hours); the pool's spot price deviates by at most 3% from the ratio of the two tokens'
  own prices; a contribution of at least $500. Contribution: the same ±2% calculation as for a price pool (crossing tick
  boundaries), the SMALLER of the two directions, each side at its OWN price of the day in USD; the same number for both
  tokens. So no token gets more than its own side, and the sum given to the two tokens is at most the pool's ±2% value
  (the quality gate checks this per pool). An unreadable pool does not count (so the depth never overstates); if the
  whole pass fails, the supplement is "not measured" that day, depth and grade come from the price pools, and the
  quality gate warns. Supplementary pools do not affect the price, the price's $1,000 minimum or cross-quote eligibility.
  Per-pool table (with reasons for excluded pools): data/depth_extra_latest.csv.
  Quotes: round 1 – USDC (= $1), USDT, WETH (in v4 also native ETH, 1:1), DAI, USDS. Round 2 (cross quote) – tokens
  graded "strong" or "medium" in round 1 (from the depth of their price pools); their price stays the round-1 price, the other tokens get a price from the
  direct and cross pools together, with the quote's price for the same window. One step (a token priced via a cross
  price is not a quote). (From 2.3.3) A pool counts at most once in a token's price and depth (by pool address), even
  if it is found both as a direct and as a cross-quote pool. (Stated from 2.4.1) The quotes' own prices come from pools
  with a built-in time average (Uniswap v3, Aero CL, v2, SushiSwap, ShibaSwap), without v4 and sampling: USDT against
  USDC, WETH and DAI against USDC and USDT; as a quote, USDS gets DAI's price for the same window (1:1 by protocol).
  Fallback when there is no market price: protocol rate (LSTs; from 2.1.0 also Lido wstETH: stEthPerToken × ETH
  price), Rocket Pool oDAO price, Curve oracle ((stated from 2.4.1) two-coin pools only; its depth is 10% of the USD
  value of the smaller side; (from 2.5.0) in a StableSwap-NG pool the oracle × the ratio of the two coins' stored rates,
  because the NG pool prices a rate-bearing coin (e.g. rETH) adjusted by its rate; if the answer has an unexpected shape
  or the multiplier is outside 0.5–5.0, the pool is left out), ERC-4626 vault rate, 1:1 conversion defined by the
  protocol. (Made precise
  in 2.3.3) A fallback price may be used only if the token has no market pool after the filters (missing or too thin
  liquidity). If there are market pools but their prices disagree (the pools agreeing with the median do not reach 2/3
  of the liquidity: DISAGREEMENT), the token gets NO fallback price that day: the price is "not measured" and the quality
  gate warns. A fallback replaces a missing market, it may not override a contradicting one. A token with a protocol
  price or a weak grade is not a member of the index.
  (Stated from 2.4.2) A network error does not change the measurement. If every endpoint fails for a required query
  (also after retries), the affected token is "not measured" that day, together with every token whose measurement
  builds on it (quote, cross-quote, the underlying of a derivation, Curve quote): no price is given from fewer pools,
  fewer samples, without the quote or by a fallback method (a fallback replaces a MISSING market; a network error is not
  that). If a round-1 quote (USDT, WETH, DAI) cannot be measured, the day's pricing is not produced (the daily run is to
  be repeated). A sample may be missing only as the chain's answer (the pool did not exist yet at that block), never
  because of a network error. Next to a token that failed on a network error, the supplementary depth is "not
  measured" that day. A back-test may not contain a day not measured because of a network error: we measure it again.
  Without errors the result is byte-identical, whichever endpoint answered.
  Coverage limit (not watched): Balancer, Fraxswap and other DEXes, v4 pools with hooks, (stated from 2.2.0)
  oracle-based AMMs (the pool price follows an external price reference, e.g. Metric), pairs whose other side is not
  on our own asset list.

### Components
1. **Capital inflow (price-neutral):** the change in quantity valued at a constant (today's) price, in 1/7/14-day
   windows, per protocol. Subset vaults (Ethena sUSDe, Sky sUSDS) are not counted in the protocol total. (from 2.5.0) For Curve, its own stablecoin (crvUSD) does not count; for Fluid, the deposit counts, not the balance.
2. **Own altcoin index:** equal-weight, daily chained index of the watchlist tokens with role "signal" and "index";
   a token with weak liquidity is not a member. (from 2.5.0) A token is an index member only if it qualified today AND
   "yesterday" (role signal or index, not weak liquidity, not a protocol-rate price). "Yesterday" = the previous
   calendar day; if that day has no measured price row at all (a fully missed day), the latest earlier data day, looking
   back at most 7 days – if it is older, there are no members that day and membership starts again. If the token has no
   price row yesterday, it did not qualify yesterday. So a token drops out at once and comes back only after 2
   consecutive qualifying days.
3. **Relative strength (RS):** the token's N-day return minus the index's N-day return, in percentage points.
4. **Flow–price gap:** gap_pp = 7-day net inflow % − 7-day RS pp.
5. **Net holder value (USD/year):** burn + buyback + payouts to holders, annualised from a 30-day window, minus
   dilution. Dilution has two parts:
   (a) emission: only from verified emission (VERIFIED_EMISSIONS; from 2.5.0 also CRV, which emits on a fixed schedule);
       dilution is the 7-day growth of supply, annualised, at today's price; supply did not grow → 0; supply
       grew for an unknown reason → not measured;
   (b) treasury / vesting outflow: tokens sent from the protocol's on-chain verified treasury addresses
       (TREASURY_HOLDERS) to another address (not between themselves, not to a burn) in the last 12 months, without
       scaling, at today's price. (From 2.3.0) A **verified protocol-controlled vault** also counts as part of the
       treasury (e.g. a delegation contract owned by the treasury; `data/protocol_vaults.csv`, with evidence and the
       date of on-chain verification): tokens going there from the treasury are not dilution, tokens going from
       there into circulation are. Until a vault is verified, tokens going there from the treasury are dilution.
       (From 2.3.4) Tokens going from the treasury to a **verified holder-reward distributor** are not dilution
       (`data/holder_reward_distributors.csv`: token, distributor address, holder reward contract address, evidence,
       date of on-chain verification; the distributor is named by the protocol's own on-chain registry, and it is
       verified on-chain that it forwards the tokens to the reward contract). Two limits, so that issued or vesting
       tokens cannot be booked as "rewards": (1) at most the amount that reached the treasury from outside (market
       purchases) in the same 12 months; (2) whatever the distributor sends anywhere other than the registered reward
       contract is dilution. Reason: the value of tokens bought back and then distributed to holders already counts as
       holder value at the buyback; counting their distribution as dilution would deduct it twice. Without an entry,
       tokens going there from the treasury are dilution; with a faulty registry, dilution is not measured.
       (from 2.5.0) SPK's verified treasury is the SPK held by the Spark SubDAO Proxy
       (0x3300f198988e4c9c63f75df86de36421f06af8c4; key "SPARK_SUBPROXY" in the Sky CHAINLOG) and by the Sky
       MCD_PAUSE_PROXY (0xbe8e3e3618f7474f8cb1d074a26affef007e98fb); SPK leaving them for another address (e.g. to the
       farming reward distributors) is dilution. Company-side custody Safes are not treasuries (their role cannot be
       proven on-chain): movements from them are not measured. Also treasuries from 2.5.0: Curve – the community fund
       (0xe3997288987e6297ad550a69b31439504f513267) and the treasury (0x6508ef65b0bd57eabd0f1d52685a70433b2d290b); Fluid
       – the treasury (0x28849d2b63fa8d361e5fc15cb8abb13019884d09); Railgun – the treasury
       (0xe8a8b458bcd1ececc6b6b58f80929b29ccecff40).
       Without a verified treasury list, or on a measurement error, dilution is not measured → net holder value is
       not measured.
   **Holder paths (from 2.3.0).** Only a registered, verified path counts as holder value (`data/holder_paths.csv`:
   token, type – burn / buyback / holder payout –, addresses, source of the evidence, date of on-chain verification,
   state, expected rhythm; a row without evidence cannot be added). Every watched token with a documented, on-chain
   traceable path is added – regardless of whether this improves or worsens its tier.
   (1) A purchase counts when the token first arrives FROM OUTSIDE at a verified protocol address of the path
       (executor, buyback Safe, treasury); further movement between known protocol addresses does not count again
       (no double counting), a token arriving from 0x0 (minted) is not a purchase. 30 days, annualised, at today's
       price. The end point of the path must verifiably be holder value: burn, holding in the protocol treasury, or
       a payout to the token's holders.
       (from 2.5.0) Tokens sent from the addresses of a measured path to a verified reward distributor are not holder
       value: they are deducted from the 30-day buyback. Verified reward distributor = an address registered with
       evidence (today the Merkl Distributor 0x3ef3d8ba38ebe18db133cec108f4d14ce00dd9ae and the Merkl fee address
       0xeac6a75e19beb1283352d24c0311de865a867dab – the on-chain `distributor()` and `feeRecipient()` of the Merkl
       DistributionCreator). If more was sent to rewards than the 30-day buyback, or the deduction cannot be measured,
       holder value is "not measured" (the value without the deduction is not published instead). Tokens coming back
       from a reward distributor are not a new buyback.
   (2) Not counted: if the bought token goes back to users (cashback, incentive, reward to non-holders), or the end
       point cannot be traced (another chain); then the token's holder value is "not measured", with the reason.
   (3) Burn: only a protocol-linked burn (from the path's address to 0x0 / 0x…dead); an unexplained decrease in supply
       is "not measured". (From 2.3.3) UNI: only burns of the fee switch count. This can be (from 2.5.0) of three kinds:
       (a) the mainnet Firepit burn (recognised by the mainnet TokenJar releasing assets in the same transaction), (b) a
       canonical bridge withdrawal to 0x…dead whose L2-side sender is a registered L2 releaser
       (`data/uni_burn_routes.csv`, from Uniswap's official address list, with evidence and the date of on-chain
       verification); (c) (from 2.5.0) the Wormhole NTT bridge: the fees of BNB Chain, Polygon and Arc are redeemed to
       0x…dead by the mainnet NttManager (0x6569925aac77d6b8bb085f31f9828ff80d5a0c44). It is a protocol burn only if the
       input of the mainnet transaction is a single Wormhole message in which the sender on the source chain is the
       registered official releaser (from Uniswap's official address list), and two hash checks pass: the message's
       identifier matches the transceiver's receive event, and the NTT message's identifier matches the NttManager's
       redeem event IN THE SAME transaction; the amount is the mainnet transfer to 0x…dead. The route is read back from
       the chain every day (whether the mainnet NttManager still registers the source-side peer); if it differs, the
       route is "other" that day. UNI reaching 0x…dead in any other way is not holder value: it is shown separately for
       information (`other_burn_30d`, token count, not annualised) and does not count for the tier. If the sum of the
       burns does not equal the increase of the dead balance, UNI holder value is "not measured".
   (4) Holder payout in another asset (e.g. ETH to stakers), only on a registered, verified path. (Specified and
       measured from 2.5.0:) payout = a transfer of a registered payout asset from a registered source address to a
       registered distributor address; its value = amount × the asset's daily price on the transfer's UTC day (no
       neighbouring day's price); holder value = (the 30-day payout − the part sent back from the distributor to the
       source or the treasury) / 30 × 365. If a sent-back item is unpriced, or more is sent back than paid out, holder
       value is "not measured". An unpriced item is left out; if less than 90% of a payout asset's 30-day amount is
       priced, holder value is "not measured". An asset sent to the distributor by another sender does not count
       (informational; above 10% of the payout the quality gate warns). Movement between registered addresses is not
       counted again. Possible move: if at least 25,000 USD of the payout asset goes to the distributor from a sender
       other than the source and distributor addresses, or from the source to an unregistered address, within 30 days
       (summed per sender, or per recipient), holder value is "not measured (possible move)". Above 20,000 items "not
       measured (truncated)". The protocol's own token cannot be a payout asset (its distribution counts as dilution).
       Only lockers / stakers receive the payout – the same as for SKY. First paths (from 2.5.0): Curve – crvUSD from
       the FeeAllocator (0x22530d384cd9915e096ead2db7f82ee81f8eb468) to the veCRV distributor (FeeDistributor
       0xD16d5eC345Dd86Fb63C6a9C43c517210F1027914), expected cadence 7 days; Railgun – WETH and DAI from the treasury
       (0xe8a8b458bcd1ececc6b6b58f80929b29ccecff40) to GovernorRewards (0xA02782CE1bF85F56f8cc7c0e66e61299AC75c86f),
       expected cadence 14 days.
   (5) Silence: if a path has been silent for longer than twice its expected rhythm, and the daily path finder finds a
       linked candidate for the same token → "not measured (possible move)" + "INTERVENTION REQUIRED!"; without a
       linked candidate the 30-day measured amount counts, and if that is 0 → verified 0 ("paused"). On a path that is
       not registered, a zero found is still not measured (not 0). (From 2.3.2) If the path finder did not run that day,
       it is unknown whether a linked candidate exists: the silent path is "not measured (the path finder did not run
       today)" that day, not verified 0 – unknown is not "none".
       (from 2.5.0) When checking a buyback path for silence, tokens arriving from the protocol's own addresses (paths,
       treasuries, executors, the deposit token contract) or from verified reward distributors are not arrivals – the
       same as in the measurement. A restart of a paused path is watched on all of the path's addresses (entry and
       "other"), except an "other" address that is also part of a "not holder value" path of the same token (the other,
       known path delivers there).
   (6) Linked candidate (on-chain): bought from a DEX on at least 2 different UTC days, for at least $25,000, sold at
       most 10% of what it bought, and its means of payment comes 1 step back from a known protocol address, OR the
       bought token goes 1 step forward to an address of the path / to a burn; supporting sign: contract / Safe. A
       regular buyer without a link is information only. (from 2.3.3 to 2.4.2) We filter every buyer that meets the
       quantity condition (≥ 2 UTC days, ≥ 25,000 USD), at most 60 buyers per token. Transfers are paged up to 20,000
       items per source. If the check is incomplete (more than 60 candidates, or the paging limit reached), it is
       unknown that day whether a linked candidate exists. Then the silent path is "not measured (the path finder's
       check was incomplete)", not a verified zero. (From 2.5.0, instead of the buyer cap) For every signal token we
       look for a linked candidate from two directions: on the sink side (N) over 30 days, on the
       source side (F) over 7 days. (N) Sink side: the token's burns (to 0x0 /
       0x…dead) with full paging; an unregistered sender that burned at least 25,000 USD on at least 2 UTC days is a
       linked candidate (if the token's registered path is the burn itself, every burn is part of the path). Here also
       the supply reconciliation: the 30-day supply change = mints − burns to 0x0; if it does not match, the token's
       holder value is "not measured" that day. (F) Source side: among addresses that receive funds in one step from the
       protocol's known addresses (without burn and payout-distributor addresses), a linked candidate is one that bought
       the token from a DEX source on at least 2 UTC days for at least 25,000 USD and sold at most 10% of what it
       bought. Paging limit: 20,000 items per source, 40,000 on the mint side; if any check is incomplete, it is unknown
       that day whether a linked candidate exists (silent path: "not measured"). If the token has no price today, the
       25,000 USD threshold cannot be evaluated: the check is incomplete. The list of the largest DEX buyers (V) is
       informational only, weekly; no decision depends on it.
   For an executor buyback the price may differ from the market by at most ±20%. (Up to 2.4.2) The price is computed
   from the executor's paired trades (the i-th token receipt with the i-th following stETH payment, 60-day look-back),
   compared with today's market price. (From 2.5.0) By an aggregate reconciliation over 60 days: the cut-off is the
   last payment in the window; the expected value of the receipts before it = Σ tokens received × (the token's daily
   price / ETH's daily price on the receipt's UTC day); this is compared with the sum of the payments after the first
   receipt (stETH). A receipt after the cut-off stays pending; if there is no daily price for a receipt's day, the
   check cannot be done. Reason: payments do not arrive trade by trade (one partial payment shifted every later pair
   of the old pairing), and the old method compared an old trade with today's price. Openly: the seller's aggregate
   price on the autumn 2026 trades was about 17–22% above the market price on the trade days (near the limit); if it
   goes above the limit, Lido's holder value is "not measured". If the check fails or cannot be done, holder value is
   not measured that day (a warning), not an error. A measurement error in the components of holder value is a warning
   (not measured); it does not stop publication.

### Candidates and tiers
- (Stated explicitly from 2.3.3) Eligibility: only a token with role "signal", a market price and a non-weak liquidity
  grade (≥ $10k within ±2%) can get a tier and r1. The other tokens' rows remain (the data is measured), but with
  `flagged = 0`, `risk_flag = 0` and the reason in `tier_reason` ("not eligible: weak liquidity" / "not eligible:
  protocol rate price"). The random selection of the backtest and of the live track record draws from the same
  eligible set.
  (from 2.5.0) A token is eligible only if it was eligible today AND "yesterday" (the same "yesterday" as for index
  membership: the previous calendar day, or after a missed day the latest earlier data day of at most 7 days). If it was
  not eligible yesterday, `tier_reason` says: "not eligible: not eligible yesterday (re-entry only after 2 consecutive
  qualifying days)". Reason: a token flipping around the threshold (Oct 2025 – Dec 2026: 441 eligibility changes over
  8,094 token-days, 82 for CRV) should not get a one-day signal; the rule was fixed without looking at return data.
- Signal: 7-day net inflow ≥ 2% AND gap_pp ≥ 5. (From 2.4.1) The thresholds are compared with the published values
  rounded to two decimals (flow_7d_pct, gap_pp) – a published gap of "5.00" always reaches the threshold. Within this,
  three tiers:
- **3 – strong:** net holder value > 0 (holders receive more value than the dilution that hits them).
- **2 – candidate (gross value creator):** gross holder value > 0, but net ≤ 0 or not measured.
- **1 – watch:** no measured positive holder value (only capital movement and price divergence).
- Every signal comes with a text reason (`tier_reason`): the gross, the outflow and the net value with numbers.
- The backtest evaluates every tier SEPARATELY; for a tier that does not prove itself (does not beat the index and the
  random selection) we do not claim it is a signal, it stays informational data only.
- Supplementary (non-filter) fields: positive days out of 7, share of the largest contributing asset, 7-day change in
  supply (> 1% = dilution warning), capacity in USD for a ±2% price impact.

### Risk flag: outflow–price gap (r1, separate output, from 2.2.0)
- Descriptive, measured state: "capital is flowing out of the protocol; the token's price relative to the index has not
  moved with it" (up to 2.4.2: "… has not yet followed" – "yet" suggested a future move, so it was replaced; earlier
  days' text does not change). **Not a sell signal, not advice.** Forbidden words in the output: sell, short, exit, target, buy.
  Field: `outflow_price_gap`.
- Trigger (the same inputs as the signal, (from 2.4.1) likewise with the published values rounded to two decimals):
  7-day net inflow ≤ −2% AND gap_pp ≤ −5. Same eligibility as the signal
  (only tokens with role "signal", not weak liquidity, with a market price).
- **R2 – aggravated:** the trigger AND (net holder value < 0 OR 7-day change in supply > 1%).
  **R1 – basic:** the trigger, without an aggravating factor. "Not measured" does not aggravate.
- Accompanying fields (not filters): `risk_reason` with numbers; `concentrated` = in a multi-asset protocol a single
  asset provides ≥ 70% of the outflow; positive days out of 7; capacity for a ±2% price impact.
- Proof: an effectiveness claim only after its own live period (at least 60 days AND at least 20 flags per tier).
  Mirrored test: whether the 7/14/28-day relative return of the flagged tokens stays further BELOW the index than
  that of 2,000 random selections; the A/B/C thresholds are the same as for the signal (with the opposite direction).
  A past test only with the "past test" label, it must not be combined with the live track record. With a C verdict it
  stays informational data.
- r1 does NOT change the selection or the tiers of the signal (2.2.0).

### Publication
- Only data that passed the quality gate (ok / warn) is published; on fail, yesterday's data stays.
- An extraordinary move confirmed by an independent source may be published at warn level, with the
  `extraordinary_move` flag.
- (from 2.5.0) In the asset-level inflow table `small_base_1d`, `small_base_7d`, `small_base_14d`: 1 if the value on the
  base day (base quantity × TODAY's price) was below 10,000 USD – the % then comes from a small base; 0 if not; empty
  ("not measured") if there is no price or no base day. Descriptive only: it does not change the signal.
- (from 2.5.0) The daily status.json names the measured block per chain (`blocks`, e.g. `{"ethereum": N}`), so the block
  is part of the daily fingerprint too; the block of a paid response matches it (the build compares them and stops on a
  difference).

### Transition to 2.5.0 (one-off, 2027-01-05)
- Clean start: Curve, Fluid and Railgun quantities are collected and published from the effective date; not for earlier
  days in the live data. From 2027-01-05 to 01-11 their 7-day inflow is "n/a" (there is no published quantity from 7 days
  before); the earliest signal for them is on 2027-01-12, the 14-day window from 2027-01-19.
- CRV, FLUID and RAIL are signal tokens from the effective date (CRV was an index member until then). FLUID and RAIL have
  no price row on the day before the effective date, so under Components point 2 they are index members from 2027-01-06 at the
  earliest, counting in the index return from the following day. Index values already published do not change (the
  quality gate checks this).
- On the effective date, existing tokens can change too: depth and liquidity grade (new supplementary pools with the new
  tokens), the index composition and with it every token's relative strength, eligibility (Components point 2, Candidates and tiers), the state
  of "not measured (truncated)" silent paths (the 60-buyer cap ends), the holder value of Lido and SPK (new price check,
  new treasury). The fingerprinted files of earlier published days do not change.
- p1 (reference price) contains the new assets' rows from the effective date; p3 (daily changes) shows the new
  protocols, signal tokens and assets as events that day.

### Data product: daily reference price (p1, separate output, from 2026-12-08)
- Per asset, the price under "Measurement" at the fixed daily block, in the published file prices_latest.csv (part of
  the daily fingerprint). For a price measured from market pools, also the +-2% depth and the liquidity grade; for the
  other assets, without market depth: a vault or protocol rate times the underlying's measured price, a price set by
  the protocol, or the price of the same asset 1:1. The method is named in every row.
- Not a live quote: every row names the block and the time the daily collection read it (read_at_utc); the averaging
  window is named in each row.
- Every asset of the daily pricing is listed. An asset without a reliable price that day is a "not measured" row with
  the reason (liquidity too thin / pools disagree / network error / measurement error / strict rule), never an estimate.
- Every row passes the strict rule of the watched tokens: a row is "not measured" if the pools used differ by more than
  8%, or the one-day move from the previous day's measured price exceeds 35% (no comparison when the previous day had
  no measured price). The thresholds are the quality gate's fail thresholds (quality_rules: DISPERSION_FAIL_PCT,
  PRICE_JUMP_FAIL_PCT); for watched tokens the gate stops at the same point.
- Prices are in USDC terms: USDC = 1 by definition (its dollar peg is not measured).
- p1 does NOT affect the signal's computation, selection, tiers or track record. No effectiveness claim is attached;
  its correctness is checkable via the daily fingerprint and on-chain.
- If p1 cannot be built without error on a day, it is not published that day (the signal can still be published).

### Data product: daily lending rates (p2, separate output, from 2026-12-11)
- Per market of Aave v3 (Ethereum Core market), SparkLend and Compound v3 (USDC and WETH markets), at the fixed daily
  block (rates_latest.csv, part of the daily fingerprint): the supply rate and the variable borrow rate as a simple
  annual rate (not compounded, rewards not included), from the protocol's own functions; 6 significant digits.
- Aave v3 / SparkLend: the rates and the state flags (frozen, paused, borrowing) from the market's configuration word and
  reserve data; every day, on every market, compared with the protocol's own reader (PoolDataProvider, its address from
  the protocol's own address registry). If any market of a protocol differs, or the comparison cannot be made, that day
  the protocol's rates (on a rate difference) or state flags (on a flag difference) are "not measured".
- Compound v3: the market's own rate functions at today's utilisation, every day compared with the value recomputed
  from the market's rate-curve parameters and stored totals; paused from the market's own pause getters, compared with
  its pause-flag bits. If any market differs, or the comparison cannot be made, that day the protocol's rates or,
  respectively, its state flags are "not measured"; there is no freeze or borrow switch (n/a).
- A row is "not measured" (with the reason) on a reading error, a rate above 1,000%, a supply rate above the borrow rate
  at Aave / Spark, an inactive market, and for one day a market listed yesterday that is gone today. If a protocol
  cannot be read today, its markets known yesterday appear with the reason. 0 is a measured zero.
- p2 does NOT affect the signal's computation, selection, tiers or track record. No effectiveness claim is attached.
- If p2 cannot be built without error on a day, it is not published that day (the signal can still be published).

### Data product: daily changes (p3, separate output, from 2026-12-12)
- What changed between the newest published data day and the previous PUBLISHED data day (changes_latest.csv, part of
  the daily fingerprint). If a day was not published, the previous published day is older; a data_gap row says so.
- State changes only, from a fixed vocabulary per kind, without measured values (prices, rates, depth): a p1 price
  measured / not measured, or the reason it is not measured changed, or the asset appeared / disappeared; a p1
  liquidity grade (only when measured on both days and either the pricing method is the same or the grade rests on
  measured +-2% pool depth on both days - a switch to or from a rate- or definition-based price is not a liquidity
  change); a p2 market's rates measured / not measured, or the reason they are not measured changed, or the market
  appeared / disappeared; a p2 market frozen / paused / borrowing (only when the state flag is confirmed on both days);
  a token entering or leaving the day's signal token list (= the /v1/signal/{TOKEN} routes); a protocol entering or
  leaving the measured protocol list; the quality gate ok / warn; the fingerprint of the methodology file changed.
- The signal's inputs (tier, risk flag, extraordinary move) are NOT part of it.
- The previous day's files come from the commit that holds its fingerprint, every file byte-identical to it; when the
  previous day has several versions, the last one (the one served), and the "compared" rows name its fingerprint. If
  this cannot be proven, there is no change list that day (never an empty list instead). One "compared" row per kind
  says whether it could be compared; a kind that was not compared has no rows.
- The subject is identified by its address (asset, or market + asset); the symbol is only a label.
- p3 does NOT affect the signal's computation, selection, tiers or track record. No effectiveness claim is attached.
- If p3 cannot be built without error on a day, it is not published that day (the signal can still be published).

## The rule of the backtest (proof)

Fixed on 2026-10-19, BEFORE the result on the back-filled data was seen (code: collector/backtest.py).
- 12 months: the first 8 are training, the last 4 the test segment; no parameter is tuned.
- For every day the signal is computed by the live code, only from the data known by then. Horizons: 7, 14 (main) and
  28 days.
- Prices (2.1.0): for the whole period uniformly recomputed with the current rules, in a separate file
  (data/reprice/prices.csv, each day at that day's measurement block); the live, timestamped data/prices.csv does not
  change.
- Dropped signals (2.1.0): if there was a price on the flagged day but none at the end of the horizon, the
  observation is left out (we do not estimate), but their number is printed per tier and horizon as "X / Y", with
  the most frequent tokens.
- Benchmark: relative return (the token minus our own altcoin index) and absolute return (cash = 0); the random
  selection = the average of all signal tokens measurable that day.
- **Placebo test:** in the test segment the signal is compared with 2,000 "blindfolded" selections (on every flagged
  day the same number of randomly chosen tokens). We measure four tiers, so on the main (14-day) horizon the signal
  must beat at least 1,976 of the 2,000 (at most 24 random selections may reach or exceed it; 1.25%), on the 7- and
  28-day horizons at least 1,901 (95%). Computation: p = (number of random selections reaching/exceeding + 1) / 2001;
  the threshold is p < 1.25% and p < 5% respectively.
- **(A) works:** on every horizon the mean relative return is > 0 and > that of the random selection, in the majority
  of months as well; the signal beats at least 1,976 of the 2,000 random selections on the main horizon and at least
  1,901 on the 7- and 28-day horizons; and over the full 12 months the relative return is >= 0 in both market regimes
  (index above / below its 60-day average); at least 20 observations.
- **(B) partly:** the condition is met on at least one horizon, and there the signal beats at least 1,976 of the 2,000.
  A narrower claim; to be sold only after confirmation by the live track record.
- **(C):** otherwise. C means: with this much data it cannot be distinguished from luck – NOT that the signal is
  certainly worthless (4 months is little to detect a smaller edge); the live track record keeps measuring.
- Test of the rule on synthetic data (tests/test_backtest.py): a signal that knows nothing and picks by coin toss got
  A in 0% and B in 1.5–5% of 200 trials (with the old, pre-tightening rule 39–52% B).
- (2.5.0) The 2.5.0 backtest ("past test") runs with the new composition over the whole period. The quantities of the
  new protocols are measured on each existing day's own measurement block, in a separate file (quantities already
  collected and fingerprinted do not change), in date order, with the same decision rule as live (the 5% threshold of
  "not measured" depends on the previous days). The path finder does not run in the backtest (a limit stated since
  2.3.0), and today's registers (assets, paths, treasuries) apply to the past too (survivorship bias). The report
  states, per protocol, the number of error days and "not measured" asset rows, and the fingerprint of the code per
  stage.

## The verdict on the live track record (from 2.3.1)

Fixed on 2026-11-05, BEFORE the first live verdict was computed (code: collector/track_record.py).
- The live track record: for every day the signal as we published it that day (only a file byte-identical to the
  daily fingerprint, timestamped on Bitcoin), the outcome from the live measured prices (data/prices.csv) and our own
  altcoin index (data/altindex.csv). A signal or price recomputed afterwards does not count.
- Only days of the current major version count (today 2.x, from 2026-10-18); days of minor versions and patches are
  added together (the meaning of the signal is the same), days of an earlier major version are not.
- The whole live period is the test segment (no training part). The tests and thresholds are the same as in the
  backtest: at least 20 observations per horizon, mean relative return > 0 and > that of the random selection, in the
  majority of months as well; placebo test with 2,000 random selections (at least 1,976 beaten on the main 14-day
  horizon, at least 1,901 on the 7- and 28-day horizons); for (A) the relative return is >= 0 in both market regimes
  over the whole live period. (A), (B), (C) mean the same.
- A verdict only after at least 60 live days (published, byte-identical days in the current major version); until
  then "not evaluable yet", with descriptive numbers only.
- Recomputed daily for the whole live period, so the verdict can change (B can become C); we always publish the
  current verdict (/performance and the `track_record` block of the responses).
- The evidence condition of a price increase ("a B or A verdict on the LIVE track record") refers to this verdict.

## Change log

| Version | Fixed | In force | Change |
| --- | --- | --- | --- |
| 2.5.0 | 2026-12-18 | 2027-01-05 | Minor version (coverage grows; the signal thresholds and the tier rule are unchanged): (1) three new protocols – Curve (DEX pools from its own registry, collateral of crvUSD and LlamaLend v1 markets; crvUSD and LP shares do not count), Fluid (stored deposit, with a per-token reconciliation guard), Railgun (balance of the shielded contract); new signal tokens: CRV, FLUID, RAIL (CRV was an index member until now). (2) For permissionless pool protocols an asset register and a daily depth condition; per-asset "not measured" (also for an asset measured yesterday and missing today), with a 5% protocol threshold; the r1 descriptive sentence: "has not moved with it" (instead of "has not yet followed"). (3) Eligibility and index membership: out at once, back only after 2 consecutive qualifying days. (4) Holder value: holder payout precisely defined and measured (Curve: crvUSD to the veCRV distributor; Railgun: WETH + DAI to GovernorRewards); CRV emission is verified emission; SPK's treasury is the SPK of the Spark SubDAO Proxy and the Sky Pause Proxy, SPK leaving it is dilution, company-side Safes are not treasuries; tokens sent to a verified reward distributor are not holder value; UNI: the Wormhole NTT route (BNB Chain, Polygon, Arc) with a verified sender is a protocol burn; Lido's executor price check by aggregate reconciliation, at the price of the receipt day. (5) Path finder: sink-side and source-side search for every signal token instead of the 60-buyer cap, with supply reconciliation; for a token without a price the check is incomplete; the silence check filters out the protocol's own addresses. (6) New fields: small_base_1d / 7d / 14d (descriptive), the `blocks` field of status.json (the day's block in the fingerprint). (7) Fix: Curve fallback price for rate-bearing tokens in StableSwap-NG pools is read with the pool's stored rate (no published value was affected). Transition: clean start, earliest signal for the new tokens on 2027-01-12. Openly: depth, grade, eligibility and relative strength of existing tokens can change on the effective date; the fingerprinted files of earlier published days do not change. Then the network-error rows of the 2.4.2 fundamentals are re-measured (D-01, closing the /corrections row) and the 2.5.0 backtest ("past test") follows. New tokens: CRV, FLUID, RAIL. |
| p3 | 2026-12-11 | 2026-12-12 | New data product (separate output; the signal version stays 2.4.2): daily changes (changes_latest.csv); rules in the section "Data product: daily changes". |
| p2 | 2026-12-10 | 2026-12-11 | New data product (separate output; the signal version stays 2.4.2): daily lending rates per market (rates_latest.csv); rules in the section "Data product: daily lending rates". |
| p1 | 2026-12-07 | 2026-12-08 | New data product (separate output; the signal version stays 2.4.2): daily reference price with liquidity (prices_latest.csv); rules in the section "Data product: daily reference price". |
| 2.4.2 | 2026-11-15 | 2026-11-16 | Fix (the code aligned with the fixed text; the measurement rules, the meaning of the signal, the thresholds and the tiers are unchanged; in force together with 2.4.0 and 2.4.1): a network (RPC) error does not change the measurement (see the "stated from 2.4.2" paragraph). When every endpoint failed for a query, the old code did not stop but gave a price from fewer pools or samples, without the quote, or by a fallback method (Curve, vault, rate) – a price that depended on the endpoint and could not be recomputed later; this contradicted the fallback rule ("only if the token has no market pool after the filters") and the recomputability of sampling. Discovery: the first stage of the 2.4.0 back-test (123 days, heavy parallel load) gave a price different from 2.3.4 on 2,449 token-days (e.g. 2025-10-27: the USDT measurement failed, WETH was priced without the USDT pools, from 5 pools instead of 10, 4,170.8 $ instead of 4,200.9 $); that stage was deleted and the back-test runs again. Openly: in the live, published data (43 days) and in the earlier back-tests there were 0 quote failures and 0 network-error rows; a silently dropped sample leaves no trace in the data – the corrected repricing compares all 386 days with the 2.3.4 prices. On-chain, the corrected code reproduced the 2.3.4 prices byte for byte on 12 days (also under load); under load 0 silently different days (a day with a network error is loudly marked for re-measurement). Endpoints (measured 2026-11-15): flashbots removed (403 on eth_call everywhere); backfill starts with the public archive endpoint, the own endpoint is only a fallback, up to the safe remainder of the monthly quota. Plan, failure modes (K1–K15), on-chain diagnostics: terv/rpc-kieses-terv.md. |
| 2.4.1 | 2026-11-15 | 2026-11-16 | Fix (the meaning of the signal, the price, the thresholds and the tier rules are unchanged; in force together with 2.4.0): (B12) the thresholds are compared with the published values rounded to two decimals – until now the unrounded floating-point value decided, so a gap published as "5.00" gave no signal because of a floating-point remainder (e.g. 8.04 − 3.04 = 4.999…), and the published number contradicted the flagged field; the same for r1 (−2%, −5 pp). (B13) the `concentrated` companion field measures, as the text says, the concentration of the OUTFLOW (the largest outflowing asset's share of the outflow); until now it used the share of the total – in- and outflowing – movement (in the 2.3.4 back-test 18 of 324 r1 rows change, all 0 -> 1; the signal and the r1 level do not change). (A5) the text made precise to match the code (the numbers do not change): v4 pool fee at most 1%; quote prices without v4 and sampling; the exact sample-block formula; the Curve oracle uses two-coin pools only, with a depth of 10% of the smaller side. (B15) the code aligned with the 2.3.0 rule: without a registered holder path a zero found is "not measured" – MORPHO's holder value was "0" until now ("no fee recipient"), from now on it is "not measured", and the reason keeps the fact verified on-chain (the fee switch is off); the tier does not change. Openly: previously published days show "0" (fingerprinted files are unchanged). |
| 2.4.0 | 2026-11-15 | 2026-11-16 | Minor version (coverage grows; the meaning of the signal, the price, the thresholds and the tier rules are unchanged): supplementary depth – pools between two listed tokens priced from our own pools, neither of them a quote, that the token's price does not use (e.g. stable–stable, BTC–BTC, ETH–ETH, two protocol tokens), now count in the token's ±2% depth (and so in its liquidity grade and published capacity). A pool gives both tokens the smaller direction, each side at its own price of the day: no token gets more than its own side, and the sum given to the two tokens is at most the pool's ±2% value (quality-gate guard). The price, its $1,000 minimum and cross-quote eligibility are unchanged. The owner's decision (2026-11-15): the "cautious variant" – instead of the draft of 2026-11-08 (a pool gives only its own side, with any counterpart), because finding off-list pairs would need a new registry and one-sided liquidity would inflate the depth. New prices.csv columns: depth_price_usd (the depth_usd before 2.4.0), depth_extra_usd, extra_pools. Openly: the depth and grade of previously published days do not change (fingerprinted files are unchanged); the back-test ("past test") with the 2.4.0 rule runs in a separate folder (reprice-2.4.0). |
| 2.3.4 | 2026-11-12 | 2026-11-13 | Fix (item T6 of the code review of 2026-11-08; the meaning of the signal, the thresholds and the tier rules are unchanged): tokens going from the treasury to a verified holder-reward distributor are not dilution, up to the amount that reached the treasury from outside in 12 months, and only if the distributor forwards to the registered reward contract (data/holder_reward_distributors.csv; first entry: SKY REWARDS_DIST_LSSKY_SKY -> REWARDS_LSSKY_SKY, from the Sky CHAINLOG, verified on-chain). The old calculation counted SKY that was bought back and then distributed to stakers twice (as holder value and as dilution): on 2026-11-12, 30,783,294 SKY / 30 days. Openly: the fingerprinted files of days published up to 2.3.3 do not change (SKY's net is stricter there), the live track record counts the published version; the major version does not change. Then recomputation of fundamentals and a new backtest ("past test"). |
| 2.3.3 | 2026-11-09 | 2026-11-10 | Fix (the code aligned with the fixed text; the meaning of the signal, the thresholds and the tier rule are unchanged; items T1–T5 of the code review of 2026-11-08): (T1) a pool counts once per token – the old code could count a pool both as a direct and as a cross-quote pool in round 2; (T2) no fallback price on a market DISAGREEMENT – the old code never switched this protection on, because the error text started with the exception name; (T3) the path finder checks every quantity candidate (at most 60, up to 20,000 transfers per source), an incomplete check is "not measured" – the old code checked only the first 6 buyers by quantity and could derive "verified 0" from that (AAVE Nov 5, 7, 8: 6 candidates, all traders); (T4) only eligible tokens (market price, non-weak liquidity) get a tier and r1, and the random selection draws from the same set – the old code also gave a tier to the weak-liquidity SPK (Nov 2–4: 1, Nov 5: 2); (T5) UNI: only fee-switch burns are holder value (mainnet Firepit + canonical bridge with a registered L2 releaser), UNI burned in other ways is `other_burn_30d` – the old code counted the whole increase of the dead balance (on Nov 9: 1,114,000 UNI / 30 days, of which verified 1,040,000, via Wormhole 74,000, foreign 0). Openly: the fingerprinted files of days published up to 2.3.2 and affected by this (SPK tier Nov 2–5; the AAVE "verified 0" days; the UNI burn) do not change; the live track record counts the published (first) version; the major version does not change (the live track record count continues). Then repricing and a new backtest ("historical test"). |
| 2.3.2 | 2026-11-06 | 2026-11-07 | Fix: if the path finder did not run that day, a silent holder path is "not measured (the path finder did not run today)", not verified 0 (until now the code treated missing path-finder data as "no linked candidate"). Openly: on 2026-11-06 the path finder did not run in the daily run because of a transient error, and AAVE's paused path was published as "verified 0"; rerun the same day at 07:35 UTC, the path finder found 0 linked candidates, so the published 0 turned out to be correct. The published file does not change. On back-filled days (without path-finder data) the documented limitation of 2.3.0 remains. |
| 2.3.1 | 2026-11-05 | 2026-11-06 | Addition: the rule of the verdict on the live track record fixed, before the first live verdict – the same tests and thresholds as the backtest, the whole live period is the test segment, only days of the current major version, at least 60 live days, recomputed daily. The computation of the signal does not change. |
| 2.3.0 | 2026-11-04 | 2026-11-05 | Minor version (coverage grows, the rule of the tiers is the same): holder value from the registered, verified paths (data/holder_paths.csv) – first arrival at the protocol's address, without double counting; silent path + linked candidate = not measured (possible move); paused, verified path = verified 0; distributed token = not measured. For dilution a verified protocol-controlled vault is part of the treasury (data/protocol_vaults.csv; empty today). Then full repricing and a new backtest ("past test"). Limitation: for back-filled days the registry of 2026-11-04 applies, and there is no old linked-candidate data; the backtest prints this. |
| 2.2.0 | 2026-11-02 | 2026-11-03 | (sequence number of the risk flag: r1, from the same day) Minor version (coverage grows, the meaning of the signal is the same): Aero CL pools (factory registry, built-in time average) and ShibaSwap (v2 factory); oracle-based AMMs stated in the limitation list. The versioning rule is extended: a separate output gets its own sequence number (r1); new output: outflow–price gap risk flag (r1, R2/R1), with its own track record. The condition for a price increase is extended with demand (100 returning paying addresses, with an exact definition) – the conditions only allow an increase. Then full repricing and a new backtest ("past test"); the 2.1.0 backtest stays published unchanged. |
| 2.1.0 | 2026-10-20 | 2026-10-21 | Minor version (coverage grows, the meaning of the signal is the same): Uniswap v4 pools without hooks (registry derived from Initialize events); sampled time average (median of 48 blocks drawn from the block hash) for pools without a built-in time average or with a short history; cross quote (tokens strong/medium in round 1, one step); wstETH protocol rate. The backtest runs on uniformly repriced prices (data/reprice/prices.csv) and prints the number of dropped signals. The live, timestamped data/prices.csv does not change. |
| 2.0.1 | 2026-10-19 | 2026-10-19 | Addition: the rule of the backtest (with a placebo test) fixed before the result was seen. The computation of the signal does not change. |
| 2.0.0 | 2026-10-17 | 2026-10-18 | Major version (the rule of the tiers changes): three tiers – 3 strong (net > 0), 2 candidate (gross > 0, net ≤ 0 or not measured), 1 watch; a reason with every signal; the backtest separately per tier. Contains the measurement rules of 1.1.0 unchanged; 1.1.0 had no live day (it would have taken effect on the same day). The back-fill and the backtest of Nov 2 measure 2.0.0. |
| 1.1.0 | 2026-10-17 | 2026-10-18 | Minor version (coverage grows): treasury/vesting outflow is added to dilution (12 months, on-chain verified addresses: Uniswap Timelock, Sky MCD_PAUSE_PROXY, Lido Agent); without a treasury list net holder value is not measured. New watched path: ether.fi buyback wallet. An error in the components of holder value is a warning. The back-fill and the backtest of Nov 2 measure this version (1.0.x had no live track record). |
| 1.0.1 | 2026-10-16 | 2026-10-17 | Fix: the executor price check from paired trades, with a 60-day look-back (payment follows receipt by days; on Oct 16 a delayed payout gave a false −53%). A failed check = not measured + warning, not a stop of the whole publication. A previously published value does not change. |
| 1.0.0 | 2026-10-16 | 2026-10-16 | First fixed version. The backtest of Nov 2 measures this version. |
