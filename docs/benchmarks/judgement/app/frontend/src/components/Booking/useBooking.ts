import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { BookingsService } from "@/client"
import type { Guest } from "@/components/Booking/GuestFields"

export function useBooking() {
  const queryClient = useQueryClient()
  const slots = useQuery({
    queryKey: ["slots"],
    queryFn: async () => (await BookingsService.readSlots()).data,
  })
  const book = useMutation({
    mutationFn: ({ slotId, guest }: { slotId: number; guest: Guest }) =>
      BookingsService.createBooking({
        body: {
          slot_id: slotId,
          name: guest.name,
          email: guest.email,
          phone: guest.phone || null,
        },
      }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["slots"] }),
  })
  const free = (slots.data ?? []).filter((slot) => slot.tables_left > 0)
  return { free, book }
}

export function timeOf(startsAt: string) {
  return new Date(startsAt).toLocaleString([], {
    dateStyle: "medium",
    timeStyle: "short",
  })
}
