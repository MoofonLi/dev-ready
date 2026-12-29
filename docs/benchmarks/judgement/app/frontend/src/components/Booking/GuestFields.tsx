import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

export type Guest = { name: string; email: string; phone: string }

export const noGuest: Guest = { name: "", email: "", phone: "" }

type GuestFieldsProps = { guest: Guest; onChange: (guest: Guest) => void }

export function GuestFields({ guest, onChange }: GuestFieldsProps) {
  return (
    <div className="grid gap-4">
      <div className="grid gap-2">
        <Label htmlFor="name">Name</Label>
        <Input
          id="name"
          value={guest.name}
          onChange={(event) => onChange({ ...guest, name: event.target.value })}
        />
      </div>
      <div className="grid gap-2">
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          value={guest.email}
          onChange={(event) =>
            onChange({ ...guest, email: event.target.value })
          }
        />
      </div>
      <div className="grid gap-2">
        <Label htmlFor="phone">Phone</Label>
        <Input
          id="phone"
          type="tel"
          value={guest.phone}
          onChange={(event) =>
            onChange({ ...guest, phone: event.target.value })
          }
        />
      </div>
    </div>
  )
}
