export function pruneCache(cache, liveContexts) {
  const live = new Set(liveContexts);
  for (const ctx of Object.keys(cache)) if (!live.has(ctx)) delete cache[ctx];
  return cache;
}

export function recordContext(cache, ctx, profile) {
  if (cache[ctx] && cache[ctx] !== profile) {
    throw new Error(`context ${ctx} is cached as profile "${cache[ctx]}", not "${profile}"`);
  }
  for (const [c, p] of Object.entries(cache)) if (p === profile && c !== ctx) delete cache[c];
  cache[ctx] = profile;
  return cache;
}
