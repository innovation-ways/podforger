/**
 * Comprehensive country and timezone data for user settings.
 *
 * Countries include ISO 3166-1 alpha-2 codes, names, and flag emojis.
 * Timezones are mapped by country code with IANA timezone identifiers.
 */

export interface Country {
  code: string;
  name: string;
  flag: string;
}

export interface TimezoneOption {
  value: string;
  label: string;
  offset: string;
}

/**
 * Top priority countries (shown first in dropdown)
 */
export const TOP_COUNTRIES: Country[] = [
  { code: 'US', name: 'United States', flag: '🇺🇸' },
  { code: 'CA', name: 'Canada', flag: '🇨🇦' },
  { code: 'GB', name: 'United Kingdom', flag: '🇬🇧' },
];

/**
 * Complete list of countries (alphabetically sorted)
 */
export const ALL_COUNTRIES: Country[] = [
  { code: 'AF', name: 'Afghanistan', flag: '🇦🇫' },
  { code: 'AL', name: 'Albania', flag: '🇦🇱' },
  { code: 'DZ', name: 'Algeria', flag: '🇩🇿' },
  { code: 'AD', name: 'Andorra', flag: '🇦🇩' },
  { code: 'AO', name: 'Angola', flag: '🇦🇴' },
  { code: 'AR', name: 'Argentina', flag: '🇦🇷' },
  { code: 'AM', name: 'Armenia', flag: '🇦🇲' },
  { code: 'AU', name: 'Australia', flag: '🇦🇺' },
  { code: 'AT', name: 'Austria', flag: '🇦🇹' },
  { code: 'AZ', name: 'Azerbaijan', flag: '🇦🇿' },
  { code: 'BH', name: 'Bahrain', flag: '🇧🇭' },
  { code: 'BD', name: 'Bangladesh', flag: '🇧🇩' },
  { code: 'BY', name: 'Belarus', flag: '🇧🇾' },
  { code: 'BE', name: 'Belgium', flag: '🇧🇪' },
  { code: 'BZ', name: 'Belize', flag: '🇧🇿' },
  { code: 'BO', name: 'Bolivia', flag: '🇧🇴' },
  { code: 'BA', name: 'Bosnia and Herzegovina', flag: '🇧🇦' },
  { code: 'BR', name: 'Brazil', flag: '🇧🇷' },
  { code: 'BG', name: 'Bulgaria', flag: '🇧🇬' },
  { code: 'KH', name: 'Cambodia', flag: '🇰🇭' },
  { code: 'CA', name: 'Canada', flag: '🇨🇦' },
  { code: 'CL', name: 'Chile', flag: '🇨🇱' },
  { code: 'CN', name: 'China', flag: '🇨🇳' },
  { code: 'CO', name: 'Colombia', flag: '🇨🇴' },
  { code: 'CR', name: 'Costa Rica', flag: '🇨🇷' },
  { code: 'HR', name: 'Croatia', flag: '🇭🇷' },
  { code: 'CU', name: 'Cuba', flag: '🇨🇺' },
  { code: 'CY', name: 'Cyprus', flag: '🇨🇾' },
  { code: 'CZ', name: 'Czech Republic', flag: '🇨🇿' },
  { code: 'DK', name: 'Denmark', flag: '🇩🇰' },
  { code: 'DO', name: 'Dominican Republic', flag: '🇩🇴' },
  { code: 'EC', name: 'Ecuador', flag: '🇪🇨' },
  { code: 'EG', name: 'Egypt', flag: '🇪🇬' },
  { code: 'SV', name: 'El Salvador', flag: '🇸🇻' },
  { code: 'EE', name: 'Estonia', flag: '🇪🇪' },
  { code: 'ET', name: 'Ethiopia', flag: '🇪🇹' },
  { code: 'FI', name: 'Finland', flag: '🇫🇮' },
  { code: 'FR', name: 'France', flag: '🇫🇷' },
  { code: 'GE', name: 'Georgia', flag: '🇬🇪' },
  { code: 'DE', name: 'Germany', flag: '🇩🇪' },
  { code: 'GH', name: 'Ghana', flag: '🇬🇭' },
  { code: 'GR', name: 'Greece', flag: '🇬🇷' },
  { code: 'GT', name: 'Guatemala', flag: '🇬🇹' },
  { code: 'HN', name: 'Honduras', flag: '🇭🇳' },
  { code: 'HK', name: 'Hong Kong', flag: '🇭🇰' },
  { code: 'HU', name: 'Hungary', flag: '🇭🇺' },
  { code: 'IS', name: 'Iceland', flag: '🇮🇸' },
  { code: 'IN', name: 'India', flag: '🇮🇳' },
  { code: 'ID', name: 'Indonesia', flag: '🇮🇩' },
  { code: 'IR', name: 'Iran', flag: '🇮🇷' },
  { code: 'IQ', name: 'Iraq', flag: '🇮🇶' },
  { code: 'IE', name: 'Ireland', flag: '🇮🇪' },
  { code: 'IL', name: 'Israel', flag: '🇮🇱' },
  { code: 'IT', name: 'Italy', flag: '🇮🇹' },
  { code: 'JM', name: 'Jamaica', flag: '🇯🇲' },
  { code: 'JP', name: 'Japan', flag: '🇯🇵' },
  { code: 'JO', name: 'Jordan', flag: '🇯🇴' },
  { code: 'KZ', name: 'Kazakhstan', flag: '🇰🇿' },
  { code: 'KE', name: 'Kenya', flag: '🇰🇪' },
  { code: 'KW', name: 'Kuwait', flag: '🇰🇼' },
  { code: 'LV', name: 'Latvia', flag: '🇱🇻' },
  { code: 'LB', name: 'Lebanon', flag: '🇱🇧' },
  { code: 'LY', name: 'Libya', flag: '🇱🇾' },
  { code: 'LT', name: 'Lithuania', flag: '🇱🇹' },
  { code: 'LU', name: 'Luxembourg', flag: '🇱🇺' },
  { code: 'MY', name: 'Malaysia', flag: '🇲🇾' },
  { code: 'MX', name: 'Mexico', flag: '🇲🇽' },
  { code: 'MD', name: 'Moldova', flag: '🇲🇩' },
  { code: 'MN', name: 'Mongolia', flag: '🇲🇳' },
  { code: 'ME', name: 'Montenegro', flag: '🇲🇪' },
  { code: 'MA', name: 'Morocco', flag: '🇲🇦' },
  { code: 'NP', name: 'Nepal', flag: '🇳🇵' },
  { code: 'NL', name: 'Netherlands', flag: '🇳🇱' },
  { code: 'NZ', name: 'New Zealand', flag: '🇳🇿' },
  { code: 'NI', name: 'Nicaragua', flag: '🇳🇮' },
  { code: 'NG', name: 'Nigeria', flag: '🇳🇬' },
  { code: 'NO', name: 'Norway', flag: '🇳🇴' },
  { code: 'OM', name: 'Oman', flag: '🇴🇲' },
  { code: 'PK', name: 'Pakistan', flag: '🇵🇰' },
  { code: 'PA', name: 'Panama', flag: '🇵🇦' },
  { code: 'PY', name: 'Paraguay', flag: '🇵🇾' },
  { code: 'PE', name: 'Peru', flag: '🇵🇪' },
  { code: 'PH', name: 'Philippines', flag: '🇵🇭' },
  { code: 'PL', name: 'Poland', flag: '🇵🇱' },
  { code: 'PT', name: 'Portugal', flag: '🇵🇹' },
  { code: 'PR', name: 'Puerto Rico', flag: '🇵🇷' },
  { code: 'QA', name: 'Qatar', flag: '🇶🇦' },
  { code: 'RO', name: 'Romania', flag: '🇷🇴' },
  { code: 'RU', name: 'Russia', flag: '🇷🇺' },
  { code: 'SA', name: 'Saudi Arabia', flag: '🇸🇦' },
  { code: 'RS', name: 'Serbia', flag: '🇷🇸' },
  { code: 'SG', name: 'Singapore', flag: '🇸🇬' },
  { code: 'SK', name: 'Slovakia', flag: '🇸🇰' },
  { code: 'SI', name: 'Slovenia', flag: '🇸🇮' },
  { code: 'ZA', name: 'South Africa', flag: '🇿🇦' },
  { code: 'KR', name: 'South Korea', flag: '🇰🇷' },
  { code: 'ES', name: 'Spain', flag: '🇪🇸' },
  { code: 'LK', name: 'Sri Lanka', flag: '🇱🇰' },
  { code: 'SE', name: 'Sweden', flag: '🇸🇪' },
  { code: 'CH', name: 'Switzerland', flag: '🇨🇭' },
  { code: 'TW', name: 'Taiwan', flag: '🇹🇼' },
  { code: 'TH', name: 'Thailand', flag: '🇹🇭' },
  { code: 'TN', name: 'Tunisia', flag: '🇹🇳' },
  { code: 'TR', name: 'Turkey', flag: '🇹🇷' },
  { code: 'UA', name: 'Ukraine', flag: '🇺🇦' },
  { code: 'AE', name: 'United Arab Emirates', flag: '🇦🇪' },
  { code: 'GB', name: 'United Kingdom', flag: '🇬🇧' },
  { code: 'US', name: 'United States', flag: '🇺🇸' },
  { code: 'UY', name: 'Uruguay', flag: '🇺🇾' },
  { code: 'UZ', name: 'Uzbekistan', flag: '🇺🇿' },
  { code: 'VE', name: 'Venezuela', flag: '🇻🇪' },
  { code: 'VN', name: 'Vietnam', flag: '🇻🇳' },
  { code: 'YE', name: 'Yemen', flag: '🇾🇪' },
  { code: 'ZM', name: 'Zambia', flag: '🇿🇲' },
  { code: 'ZW', name: 'Zimbabwe', flag: '🇿🇼' },
];

/**
 * Get ordered country list (top countries first, then separator, then all others)
 */
export function getOrderedCountries(): Country[] {
  // Remove top countries from the all countries list
  const topCodes = new Set(TOP_COUNTRIES.map(c => c.code));
  const remainingCountries = ALL_COUNTRIES.filter(c => !topCodes.has(c.code));

  return [...TOP_COUNTRIES, ...remainingCountries];
}

/**
 * Timezone mappings by country code
 * Each country maps to an array of timezone options with labels and UTC offsets
 */
export const COUNTRY_TIMEZONES: Record<string, TimezoneOption[]> = {
  US: [
    { value: 'America/New_York', label: 'Eastern Time (ET)', offset: 'UTC-5/-4' },
    { value: 'America/Chicago', label: 'Central Time (CT)', offset: 'UTC-6/-5' },
    { value: 'America/Denver', label: 'Mountain Time (MT)', offset: 'UTC-7/-6' },
    { value: 'America/Phoenix', label: 'Arizona (MST)', offset: 'UTC-7' },
    { value: 'America/Los_Angeles', label: 'Pacific Time (PT)', offset: 'UTC-8/-7' },
    { value: 'America/Anchorage', label: 'Alaska Time (AKT)', offset: 'UTC-9/-8' },
    { value: 'Pacific/Honolulu', label: 'Hawaii Time (HT)', offset: 'UTC-10' },
  ],
  CA: [
    { value: 'America/St_Johns', label: 'Newfoundland Time (NT)', offset: 'UTC-3:30/-2:30' },
    { value: 'America/Halifax', label: 'Atlantic Time (AT)', offset: 'UTC-4/-3' },
    { value: 'America/Toronto', label: 'Eastern Time (ET)', offset: 'UTC-5/-4' },
    { value: 'America/Winnipeg', label: 'Central Time (CT)', offset: 'UTC-6/-5' },
    { value: 'America/Edmonton', label: 'Mountain Time (MT)', offset: 'UTC-7/-6' },
    { value: 'America/Vancouver', label: 'Pacific Time (PT)', offset: 'UTC-8/-7' },
  ],
  GB: [
    { value: 'Europe/London', label: 'London (GMT/BST)', offset: 'UTC+0/+1' },
  ],
  AU: [
    { value: 'Australia/Perth', label: 'Western (AWST)', offset: 'UTC+8' },
    { value: 'Australia/Darwin', label: 'Central (ACST)', offset: 'UTC+9:30' },
    { value: 'Australia/Adelaide', label: 'Central - Adelaide (ACDT)', offset: 'UTC+9:30/+10:30' },
    { value: 'Australia/Brisbane', label: 'Eastern - Brisbane (AEST)', offset: 'UTC+10' },
    { value: 'Australia/Sydney', label: 'Eastern - Sydney (AEDT)', offset: 'UTC+10/+11' },
  ],
  BR: [
    { value: 'America/Noronha', label: 'Fernando de Noronha (FNT)', offset: 'UTC-2' },
    { value: 'America/Sao_Paulo', label: 'São Paulo (BRT)', offset: 'UTC-3' },
    { value: 'America/Manaus', label: 'Manaus (AMT)', offset: 'UTC-4' },
    { value: 'America/Rio_Branco', label: 'Acre (ACT)', offset: 'UTC-5' },
  ],
  MX: [
    { value: 'America/Cancun', label: 'Cancún (EST)', offset: 'UTC-5' },
    { value: 'America/Mexico_City', label: 'Mexico City (CST)', offset: 'UTC-6' },
    { value: 'America/Chihuahua', label: 'Chihuahua (MST)', offset: 'UTC-7' },
    { value: 'America/Tijuana', label: 'Tijuana (PST)', offset: 'UTC-8/-7' },
  ],
  RU: [
    { value: 'Europe/Kaliningrad', label: 'Kaliningrad', offset: 'UTC+2' },
    { value: 'Europe/Moscow', label: 'Moscow', offset: 'UTC+3' },
    { value: 'Europe/Samara', label: 'Samara', offset: 'UTC+4' },
    { value: 'Asia/Yekaterinburg', label: 'Yekaterinburg', offset: 'UTC+5' },
    { value: 'Asia/Omsk', label: 'Omsk', offset: 'UTC+6' },
    { value: 'Asia/Krasnoyarsk', label: 'Krasnoyarsk', offset: 'UTC+7' },
    { value: 'Asia/Irkutsk', label: 'Irkutsk', offset: 'UTC+8' },
    { value: 'Asia/Yakutsk', label: 'Yakutsk', offset: 'UTC+9' },
    { value: 'Asia/Vladivostok', label: 'Vladivostok', offset: 'UTC+10' },
    { value: 'Asia/Kamchatka', label: 'Kamchatka', offset: 'UTC+12' },
  ],
  CN: [
    { value: 'Asia/Shanghai', label: 'China Standard Time (CST)', offset: 'UTC+8' },
  ],
  IN: [
    { value: 'Asia/Kolkata', label: 'India Standard Time (IST)', offset: 'UTC+5:30' },
  ],
  JP: [
    { value: 'Asia/Tokyo', label: 'Japan Standard Time (JST)', offset: 'UTC+9' },
  ],
  KR: [
    { value: 'Asia/Seoul', label: 'Korea Standard Time (KST)', offset: 'UTC+9' },
  ],
  FR: [
    { value: 'Europe/Paris', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  DE: [
    { value: 'Europe/Berlin', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  IT: [
    { value: 'Europe/Rome', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  ES: [
    { value: 'Europe/Madrid', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
    { value: 'Atlantic/Canary', label: 'Canary Islands (WET)', offset: 'UTC+0/+1' },
  ],
  PT: [
    { value: 'Europe/Lisbon', label: 'Western European Time (WET)', offset: 'UTC+0/+1' },
    { value: 'Atlantic/Azores', label: 'Azores (AZOT)', offset: 'UTC-1/+0' },
  ],
  NL: [
    { value: 'Europe/Amsterdam', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  BE: [
    { value: 'Europe/Brussels', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  CH: [
    { value: 'Europe/Zurich', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  AT: [
    { value: 'Europe/Vienna', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  SE: [
    { value: 'Europe/Stockholm', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  NO: [
    { value: 'Europe/Oslo', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  DK: [
    { value: 'Europe/Copenhagen', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  FI: [
    { value: 'Europe/Helsinki', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  PL: [
    { value: 'Europe/Warsaw', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  GR: [
    { value: 'Europe/Athens', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  TR: [
    { value: 'Europe/Istanbul', label: 'Turkey Time (TRT)', offset: 'UTC+3' },
  ],
  AE: [
    { value: 'Asia/Dubai', label: 'Gulf Standard Time (GST)', offset: 'UTC+4' },
  ],
  SA: [
    { value: 'Asia/Riyadh', label: 'Arabia Standard Time (AST)', offset: 'UTC+3' },
  ],
  ZA: [
    { value: 'Africa/Johannesburg', label: 'South Africa Standard Time (SAST)', offset: 'UTC+2' },
  ],
  EG: [
    { value: 'Africa/Cairo', label: 'Eastern European Time (EET)', offset: 'UTC+2' },
  ],
  NZ: [
    { value: 'Pacific/Auckland', label: 'New Zealand Standard Time (NZST)', offset: 'UTC+12/+13' },
  ],
  SG: [
    { value: 'Asia/Singapore', label: 'Singapore Time (SGT)', offset: 'UTC+8' },
  ],
  HK: [
    { value: 'Asia/Hong_Kong', label: 'Hong Kong Time (HKT)', offset: 'UTC+8' },
  ],
  TH: [
    { value: 'Asia/Bangkok', label: 'Indochina Time (ICT)', offset: 'UTC+7' },
  ],
  ID: [
    { value: 'Asia/Jakarta', label: 'Western Indonesia Time (WIB)', offset: 'UTC+7' },
    { value: 'Asia/Makassar', label: 'Central Indonesia Time (WITA)', offset: 'UTC+8' },
    { value: 'Asia/Jayapura', label: 'Eastern Indonesia Time (WIT)', offset: 'UTC+9' },
  ],
  PH: [
    { value: 'Asia/Manila', label: 'Philippine Time (PHT)', offset: 'UTC+8' },
  ],
  VN: [
    { value: 'Asia/Ho_Chi_Minh', label: 'Indochina Time (ICT)', offset: 'UTC+7' },
  ],
  MY: [
    { value: 'Asia/Kuala_Lumpur', label: 'Malaysia Time (MYT)', offset: 'UTC+8' },
  ],
  AR: [
    { value: 'America/Argentina/Buenos_Aires', label: 'Argentina Time (ART)', offset: 'UTC-3' },
  ],
  CL: [
    { value: 'America/Santiago', label: 'Chile Standard Time (CLT)', offset: 'UTC-4/-3' },
  ],
  CO: [
    { value: 'America/Bogota', label: 'Colombia Time (COT)', offset: 'UTC-5' },
  ],
  PE: [
    { value: 'America/Lima', label: 'Peru Time (PET)', offset: 'UTC-5' },
  ],
  VE: [
    { value: 'America/Caracas', label: 'Venezuela Time (VET)', offset: 'UTC-4' },
  ],
  IE: [
    { value: 'Europe/Dublin', label: 'Greenwich Mean Time (GMT)', offset: 'UTC+0/+1' },
  ],
  IL: [
    { value: 'Asia/Jerusalem', label: 'Israel Standard Time (IST)', offset: 'UTC+2/+3' },
  ],
  UA: [
    { value: 'Europe/Kyiv', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  CZ: [
    { value: 'Europe/Prague', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  HU: [
    { value: 'Europe/Budapest', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  RO: [
    { value: 'Europe/Bucharest', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  BG: [
    { value: 'Europe/Sofia', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  RS: [
    { value: 'Europe/Belgrade', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  HR: [
    { value: 'Europe/Zagreb', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  SI: [
    { value: 'Europe/Ljubljana', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  SK: [
    { value: 'Europe/Bratislava', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  LT: [
    { value: 'Europe/Vilnius', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  LV: [
    { value: 'Europe/Riga', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  EE: [
    { value: 'Europe/Tallinn', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  IS: [
    { value: 'Atlantic/Reykjavik', label: 'Greenwich Mean Time (GMT)', offset: 'UTC+0' },
  ],
  PK: [
    { value: 'Asia/Karachi', label: 'Pakistan Standard Time (PKT)', offset: 'UTC+5' },
  ],
  BD: [
    { value: 'Asia/Dhaka', label: 'Bangladesh Standard Time (BST)', offset: 'UTC+6' },
  ],
  LK: [
    { value: 'Asia/Colombo', label: 'India Standard Time (IST)', offset: 'UTC+5:30' },
  ],
  NP: [
    { value: 'Asia/Kathmandu', label: 'Nepal Time (NPT)', offset: 'UTC+5:45' },
  ],
  KZ: [
    { value: 'Asia/Almaty', label: 'Alma-Ata Time', offset: 'UTC+6' },
  ],
  UZ: [
    { value: 'Asia/Tashkent', label: 'Uzbekistan Time (UZT)', offset: 'UTC+5' },
  ],
  GE: [
    { value: 'Asia/Tbilisi', label: 'Georgia Standard Time (GET)', offset: 'UTC+4' },
  ],
  AM: [
    { value: 'Asia/Yerevan', label: 'Armenia Time (AMT)', offset: 'UTC+4' },
  ],
  AZ: [
    { value: 'Asia/Baku', label: 'Azerbaijan Time (AZT)', offset: 'UTC+4' },
  ],
  KE: [
    { value: 'Africa/Nairobi', label: 'East Africa Time (EAT)', offset: 'UTC+3' },
  ],
  NG: [
    { value: 'Africa/Lagos', label: 'West Africa Time (WAT)', offset: 'UTC+1' },
  ],
  GH: [
    { value: 'Africa/Accra', label: 'Greenwich Mean Time (GMT)', offset: 'UTC+0' },
  ],
  ET: [
    { value: 'Africa/Addis_Ababa', label: 'East Africa Time (EAT)', offset: 'UTC+3' },
  ],
  MA: [
    { value: 'Africa/Casablanca', label: 'Western European Time (WET)', offset: 'UTC+0/+1' },
  ],
  TN: [
    { value: 'Africa/Tunis', label: 'Central European Time (CET)', offset: 'UTC+1' },
  ],
  LY: [
    { value: 'Africa/Tripoli', label: 'Eastern European Time (EET)', offset: 'UTC+2' },
  ],
  IQ: [
    { value: 'Asia/Baghdad', label: 'Arabia Standard Time (AST)', offset: 'UTC+3' },
  ],
  IR: [
    { value: 'Asia/Tehran', label: 'Iran Standard Time (IRST)', offset: 'UTC+3:30' },
  ],
  JO: [
    { value: 'Asia/Amman', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  LB: [
    { value: 'Asia/Beirut', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  KW: [
    { value: 'Asia/Kuwait', label: 'Arabia Standard Time (AST)', offset: 'UTC+3' },
  ],
  QA: [
    { value: 'Asia/Qatar', label: 'Arabia Standard Time (AST)', offset: 'UTC+3' },
  ],
  BH: [
    { value: 'Asia/Bahrain', label: 'Arabia Standard Time (AST)', offset: 'UTC+3' },
  ],
  OM: [
    { value: 'Asia/Muscat', label: 'Gulf Standard Time (GST)', offset: 'UTC+4' },
  ],
  YE: [
    { value: 'Asia/Aden', label: 'Arabia Standard Time (AST)', offset: 'UTC+3' },
  ],
  TW: [
    { value: 'Asia/Taipei', label: 'Taipei Standard Time (TST)', offset: 'UTC+8' },
  ],
  MN: [
    { value: 'Asia/Ulaanbaatar', label: 'Ulaanbaatar Time (ULAT)', offset: 'UTC+8' },
  ],
  KH: [
    { value: 'Asia/Phnom_Penh', label: 'Indochina Time (ICT)', offset: 'UTC+7' },
  ],
  JM: [
    { value: 'America/Jamaica', label: 'Eastern Standard Time (EST)', offset: 'UTC-5' },
  ],
  CR: [
    { value: 'America/Costa_Rica', label: 'Central Standard Time (CST)', offset: 'UTC-6' },
  ],
  PA: [
    { value: 'America/Panama', label: 'Eastern Standard Time (EST)', offset: 'UTC-5' },
  ],
  GT: [
    { value: 'America/Guatemala', label: 'Central Standard Time (CST)', offset: 'UTC-6' },
  ],
  HN: [
    { value: 'America/Tegucigalpa', label: 'Central Standard Time (CST)', offset: 'UTC-6' },
  ],
  SV: [
    { value: 'America/El_Salvador', label: 'Central Standard Time (CST)', offset: 'UTC-6' },
  ],
  NI: [
    { value: 'America/Managua', label: 'Central Standard Time (CST)', offset: 'UTC-6' },
  ],
  BZ: [
    { value: 'America/Belize', label: 'Central Standard Time (CST)', offset: 'UTC-6' },
  ],
  BO: [
    { value: 'America/La_Paz', label: 'Bolivia Time (BOT)', offset: 'UTC-4' },
  ],
  PY: [
    { value: 'America/Asuncion', label: 'Paraguay Time (PYT)', offset: 'UTC-4/-3' },
  ],
  UY: [
    { value: 'America/Montevideo', label: 'Uruguay Time (UYT)', offset: 'UTC-3' },
  ],
  EC: [
    { value: 'America/Guayaquil', label: 'Ecuador Time (ECT)', offset: 'UTC-5' },
  ],
  DO: [
    { value: 'America/Santo_Domingo', label: 'Atlantic Standard Time (AST)', offset: 'UTC-4' },
  ],
  PR: [
    { value: 'America/Puerto_Rico', label: 'Atlantic Standard Time (AST)', offset: 'UTC-4' },
  ],
  CU: [
    { value: 'America/Havana', label: 'Cuba Standard Time (CST)', offset: 'UTC-5/-4' },
  ],
  CY: [
    { value: 'Asia/Nicosia', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  LU: [
    { value: 'Europe/Luxembourg', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  ME: [
    { value: 'Europe/Podgorica', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  BA: [
    { value: 'Europe/Sarajevo', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  AL: [
    { value: 'Europe/Tirane', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  MD: [
    { value: 'Europe/Chisinau', label: 'Eastern European Time (EET)', offset: 'UTC+2/+3' },
  ],
  BY: [
    { value: 'Europe/Minsk', label: 'Moscow Standard Time (MSK)', offset: 'UTC+3' },
  ],
  AF: [
    { value: 'Asia/Kabul', label: 'Afghanistan Time (AFT)', offset: 'UTC+4:30' },
  ],
  AD: [
    { value: 'Europe/Andorra', label: 'Central European Time (CET)', offset: 'UTC+1/+2' },
  ],
  AO: [
    { value: 'Africa/Luanda', label: 'West Africa Time (WAT)', offset: 'UTC+1' },
  ],
  ZM: [
    { value: 'Africa/Lusaka', label: 'Central Africa Time (CAT)', offset: 'UTC+2' },
  ],
  ZW: [
    { value: 'Africa/Harare', label: 'Central Africa Time (CAT)', offset: 'UTC+2' },
  ],
};

/**
 * Get timezones for a specific country code.
 * Returns default UTC option if country has no specific timezones defined.
 */
export function getTimezonesForCountry(countryCode: string | null): TimezoneOption[] {
  if (!countryCode) {
    return [{ value: 'UTC', label: 'UTC (Coordinated Universal Time)', offset: 'UTC+0' }];
  }

  return COUNTRY_TIMEZONES[countryCode] || [
    { value: 'UTC', label: 'UTC (Coordinated Universal Time)', offset: 'UTC+0' }
  ];
}

/**
 * Get country by code
 */
export function getCountryByCode(code: string | null): Country | null {
  if (!code) return null;
  return ALL_COUNTRIES.find(c => c.code === code) || null;
}
