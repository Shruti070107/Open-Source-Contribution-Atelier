import { useParams, Link } from "react-router-dom";
import { FolderTree } from "../components/documents/FolderTree";
import { useOrganizationDocuments } from "../hooks/useOrganizationDocuments";

export function OrganizationDocumentsPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const id = orgId ? Number(orgId) : undefined;

  const {
    documents,
    isLoading,
    createDocument,
    moveDocument,
    deleteDocument,
  } = useOrganizationDocuments(id);

  if (isLoading) {
    return (
      <div className="p-8 text-center text-muted dark:text-[#a0988c]">
        Loading documents...
      </div>
    );
  }

  return (
    <div className="w-full max-w-3xl mx-auto p-4 md:p-8 flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-black text-text dark:text-[#f0ebe2]">
            Club Documents
          </h1>
          <p className="text-xs text-muted dark:text-[#a0988c] font-mono">
            Drag files into folders to organize them
          </p>
        </div>
      </div>

      <FolderTree
        documents={documents}
        orgId={id!}
        onCreateFolder={(name, parentId) =>
          createDocument.mutate({ name, is_folder: true, parent_id: parentId })
        }
        onMoveDocument={(docId, targetFolderId) =>
          moveDocument.mutate({ id: docId, parent_id: targetFolderId })
        }
        onDeleteDocument={(docId) => deleteDocument.mutate(docId)}
      />
    </div>
  );
}
