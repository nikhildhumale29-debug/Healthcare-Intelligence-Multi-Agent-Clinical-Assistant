import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";

type ConsentState = { sharing_allowed: boolean };

export function Consent({ patientId }: { patientId: string }) {
  const queryClient = useQueryClient();
  const path = `/patients/${patientId}/consent`;
  const { data, error } = useQuery({
    queryKey: ["consent", patientId],
    queryFn: () => api<ConsentState>(path),
  });
  const change = useMutation({
    mutationFn: (sharing_allowed: boolean) =>
      api<ConsentState>(path, { sharing_allowed }, "PUT"),
    onSuccess: (saved) => queryClient.setQueryData(["consent", patientId], saved),
  });

  if (error) return <p className="error">{error.message}</p>;
  if (!data) return null;

  return (
    <div className="row">
      <span>
        {data.sharing_allowed
          ? "Healthcare professionals can see your record."
          : "Your record is hidden from healthcare professionals."}
      </span>
      <button disabled={change.isPending} onClick={() => change.mutate(!data.sharing_allowed)}>
        {data.sharing_allowed ? "Stop sharing" : "Share again"}
      </button>
      {change.error && <span className="error">{change.error.message}</span>}
    </div>
  );
}
