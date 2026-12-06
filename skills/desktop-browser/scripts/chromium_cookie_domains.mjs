export const DEFAULT_DOMAINS = '(^|\\.)google\\.(com|[a-z]{2}|co\\.[a-z]{2}|com\\.[a-z]{2})$|(^|\\.)youtube\\.com$';

export function domainFilter(pattern) {
  return new RegExp(pattern || DEFAULT_DOMAINS);
}
