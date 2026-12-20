import { Gauge, MapPinned, Route, ShieldAlert, ClipboardCheck } from 'lucide-react'

export const navItems = [
  { to: '/', label: 'Overview', icon: Gauge, end: true },
  { to: '/corridors', label: 'Corridors', icon: Route, end: false },
  { to: '/zones', label: 'Alert zones', icon: ShieldAlert, end: false },
  { to: '/trips', label: 'Trip replay', icon: MapPinned, end: false },
  { to: '/quality', label: 'Data quality', icon: ClipboardCheck, end: false },
] as const
