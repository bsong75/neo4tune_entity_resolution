export const NODE_COLORS = {
  RawRecord: '#8B5E3C',
  Phone: '#C4883C',
  Email: '#D4A76A',
  Address: '#A0522D',
  DOB: '#6B8F71',
  SSN: '#BF4F3A',
  ResolvedEntity: '#DAA520',
};

export const NODE_LABELS = {
  RawRecord: 'RR',
  Phone: 'Ph',
  Email: 'Em',
  Address: 'Addr',
  DOB: 'DOB',
  SSN: 'SSN',
  ResolvedEntity: 'RE',
};

export const NODE_ICONS = {
  RawRecord: '\u{1F464}',
  Phone: '\u{1F4F1}',
  Email: '\u2709\uFE0F',
  Address: '\u{1F4CD}',
  DOB: '\u{1F382}',
  SSN: '\u{1F512}',
  ResolvedEntity: '\u2705',
};

export const NODE_SIZES = {
  ResolvedEntity: 14,
  RawRecord: 10,
  Phone: 6,
  Email: 6,
  Address: 6,
  DOB: 6,
  SSN: 6,
};

export const NODE_DISPLAY_PROPERTY = {
  RawRecord: 'first_name',
  Phone: 'number',
  Email: 'address',
  Address: 'value',
  DOB: 'date',
  SSN: 'number',
  ResolvedEntity: 'entity_id',
};

export const EDGE_COLORS = {
  HAS_PHONE: '#C4883C',
  HAS_EMAIL: '#D4A76A',
  HAS_ADDRESS: '#A0522D',
  HAS_DOB: '#6B8F71',
  HAS_SSN: '#BF4F3A',
  MATCHES: '#DAA520',
  RESOLVED_TO: '#8B5E3C',
};
