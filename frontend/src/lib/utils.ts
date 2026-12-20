import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

const numberFormat = new Intl.NumberFormat('en-IN')

export function formatCount(value: number) {
  return numberFormat.format(value)
}

export function formatKm(metres: number) {
  return `${(metres / 1000).toFixed(2)} km`
}

/** Chainage notation used on Indian highways: km+metres, e.g. 12+340. */
export function formatChainage(metres: number) {
  const km = Math.floor(metres / 1000)
  const m = Math.round(metres % 1000)
  return `${km}+${String(m).padStart(3, '0')}`
}
