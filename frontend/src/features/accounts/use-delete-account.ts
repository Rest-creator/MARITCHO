import { useMutation } from "@tanstack/react-query";

import { deleteMyAccount } from "@/core/api/endpoints";
import { SEND_NOW, sendNow } from "@/core/query/send-now";

/** Never queued: deleting happens now, or the person is told it didn't. */
export function useDeleteAccount() {
  return useMutation({
    ...SEND_NOW,
    mutationFn: (password: string) => sendNow(() => deleteMyAccount(password)),
  });
}
