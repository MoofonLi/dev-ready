import type { Cancellation } from "@/components/Booking/useCancel"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"

type CancelFieldsProps = {
  value: Cancellation
  onChange: (value: Cancellation) => void
}

export function CancelFields({ value, onChange }: CancelFieldsProps) {
  return (
    <div className="grid gap-4">
      <div className="grid gap-2">
        <Label htmlFor="number">Booking number</Label>
        <Input
          id="number"
          inputMode="numeric"
          value={value.number}
          onChange={(event) =>
            onChange({ ...value, number: event.target.value })
          }
        />
      </div>
      <div className="grid gap-2">
        <Label htmlFor="email">Email</Label>
        <Input
          id="email"
          type="email"
          value={value.email}
          onChange={(event) =>
            onChange({ ...value, email: event.target.value })
          }
        />
      </div>
    </div>
  )
}
