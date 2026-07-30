import { useState } from "react";
import { DndContext, type DragEndEvent } from "@dnd-kit/core";
import { FolderPlus, FileUp } from "lucide-react";
import { FolderTreeItem } from "./FolderTreeItem";
import { type DocumentNode } from "../../hooks/useOrganizationDocuments";

interface FolderTreeProps {
  documents: DocumentNode[];
  orgId: number;
  onCreateFolder: (name: string, parentId?: number | null) => void;
  onMoveDocument: (id: number, parentId: number | null) => void;
  onDeleteDocument: (id: number) => void;
}

export function FolderTree({
  documents,
  onCreateFolder,
  onMoveDocument,
  onDeleteDocument,
}: FolderTreeProps) {
  const [newFolderName, setNewFolderName] = useState("");

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    if (!over) return;

    const activeId = Number(active.id.toString().replace("item-", ""));
    const overId = over.id.toString();

    // Only handle drops on folder targets
    if (!overId.startsWith("folder-")) return;

    const targetFolderId = Number(overId.replace("folder-", ""));
    if (activeId === targetFolderId) return;

    onMoveDocument(activeId, targetFolderId);
  };

  const handleCreateRootFolder = () => {
    const name = newFolderName.trim();
    if (!name) return;
    onCreateFolder(name, null);
    setNewFolderName("");
  };

  return (
    <DndContext onDragEnd={handleDragEnd}>
      <div className="flex flex-col gap-4">
        {/* Toolbar */}
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={newFolderName}
            onChange={(e) => setNewFolderName(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleCreateRootFolder()}
            placeholder="New folder name..."
            className="flex-1 px-3 py-1.5 text-sm bg-white dark:bg-[#151411] border border-black/10 dark:border-[#2e2924] rounded-lg focus:outline-none focus:ring-2 focus:ring-accent/50"
          />
          <button
            onClick={handleCreateRootFolder}
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-bold bg-accent text-white rounded-lg hover:bg-accent/90 transition-colors"
          >
            <FolderPlus className="w-3.5 h-3.5" />
            Folder
          </button>
        </div>

        {/* Tree */}
        <div className="bg-white dark:bg-[#151411] border border-black/10 dark:border-[#2e2924] rounded-xl p-3 min-h-[200px]">
          {documents.length === 0 ? (
            <div className="flex flex-col items-center justify-center gap-2 py-12 text-muted dark:text-[#a0988c]">
              <FileUp className="w-8 h-8 opacity-40" />
              <p className="text-sm">No documents yet. Create a folder to get started.</p>
            </div>
          ) : (
            documents.map((doc) => (
              <FolderTreeItem
                key={doc.id}
                node={doc}
                depth={0}
                onDelete={onDeleteDocument}
              />
            ))
          )}
        </div>
      </div>
    </DndContext>
  );
}
