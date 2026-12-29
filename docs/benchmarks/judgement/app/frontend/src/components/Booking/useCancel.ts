import { useMutation } from "@tanstack/react-query"

import { BookingsService } from "@/client"

export type Cancellation = { number: string; email: string }

export function useCancel() {
  return useMutation({
    mutationFn: ({ number, email }: Cancellation) =>
      BookingsService.cancelOwnBooking({
        path: { id: Number(number) },
        body: { email },
      }),
  })
}
