import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { fetchApi } from "../lib/api";

export interface DocumentNode {
  id: number;
  organization: number;
  parent: number | null;
  is_folder: boolean;
  name: string;
  file: string | null;
  file_url: string | null;
  created_by: number | null;
  created_by_name: string;
  created_at: string;
  updated_at: string;
  children: DocumentNode[];
}

export function useOrganizationDocuments(orgId: number | undefined) {
  const queryClient = useQueryClient();
  const queryKey = ["org-documents", orgId];

  const { data: documents = [], isLoading } = useQuery<DocumentNode[]>({
    queryKey,
    queryFn: () =>
      fetchApi(`/organizations/${orgId}/documents/`, {
        suppressErrorToast: true,
      }),
    enabled: !!orgId,
  });

  const createDocument = useMutation({
    mutationFn: async (data: { name: string; is_folder: boolean; parent_id?: number | null }) => {
      return fetchApi(`/organizations/${orgId}/documents/`, {
        method: "POST",
        body: JSON.stringify({ name: data.name, is_folder: data.is_folder, parent: data.parent_id ?? null }),
        headers: { "Content-Type": "application/json" },
      });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });

  const moveDocument = useMutation({
    mutationFn: async ({ id, parent_id }: { id: number; parent_id: number | null }) => {
      return fetchApi(`/organizations/${orgId}/documents/${id}/move/`, {
        method: "PATCH",
        body: JSON.stringify({ parent_id }),
        headers: { "Content-Type": "application/json" },
      });
    },
    onMutate: async ({ id, parent_id }) => {
      await queryClient.cancelQueries({ queryKey });
      const previous = queryClient.getQueryData<DocumentNode[]>(queryKey);
      queryClient.setQueryData<DocumentNode[]>(queryKey, (old) => {
        if (!old) return old;
        const moveNode = (nodes: DocumentNode[]): DocumentNode[] => {
          const nodeIndex = nodes.findIndex((n) => n.id === id);
          if (nodeIndex !== -1) {
            const [node] = nodes.splice(nodeIndex, 1);
            node.parent = parent_id;
            if (parent_id !== null) {
              const addTo = (items: DocumentNode[]): boolean => {
                for (const item of items) {
                  if (item.id === parent_id) {
                    item.children = [...(item.children || []), node];
                    return true;
                  }
                  if (item.children?.length && addTo(item.children)) return true;
                }
                return false;
              };
              addTo(old);
            } else {
              nodes.push(node);
            }
          } else {
            for (const n of nodes) {
              if (n.children?.length) moveNode(n.children);
            }
          }
          return [...old];
        };
        const copy = JSON.parse(JSON.stringify(old));
        moveNode(copy);
        return copy;
      });
      return { previous };
    },
    onError: (_err, _vars, context) => {
      if (context?.previous) {
        queryClient.setQueryData(queryKey, context.previous);
      }
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey }),
  });

  const deleteDocument = useMutation({
    mutationFn: async (id: number) => {
      return fetchApi(`/organizations/${orgId}/documents/${id}/`, {
        method: "DELETE",
      });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey }),
  });

  return { documents, isLoading, createDocument, moveDocument, deleteDocument };
}
