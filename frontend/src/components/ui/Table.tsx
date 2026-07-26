import type { HTMLAttributes, TdHTMLAttributes, ThHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

export function Table({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLTableElement>) {
  return (
    <table
      className={cn('w-full border-collapse text-sm', className)}
      {...props}
    >
      {children}
    </table>
  )
}

export function Th({
  className,
  children,
  ...props
}: ThHTMLAttributes<HTMLTableCellElement>) {
  return (
    <th
      className={cn(
        'mono border-b border-border px-4 py-2.5 text-left text-[10.5px] font-medium uppercase tracking-wider text-text-muted',
        className
      )}
      {...props}
    >
      {children}
    </th>
  )
}

export function Td({
  className,
  children,
  ...props
}: TdHTMLAttributes<HTMLTableCellElement>) {
  return (
    <td
      className={cn('border-b border-border px-4 py-3 align-middle', className)}
      {...props}
    >
      {children}
    </td>
  )
}

export function Tr({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLTableRowElement>) {
  return (
    <tr className={cn('transition-colors duration-200', className)} {...props}>
      {children}
    </tr>
  )
}
