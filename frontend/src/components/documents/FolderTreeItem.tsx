import { useDraggable, useDroppable } from "@dnd-kit/core";
import { Folder, FileText, Trash2 } from "lucide-react";
import { type DocumentNode } from "../../hooks/useOrganizationDocuments";

interface FolderTreeItemProps {
  node: DocumentNode;
  depth: number;
  onDelete: (id: number) => void;
}

export function FolderTreeItem({ node, depth, onDelete }: FolderTreeItemProps) {
  const { isOver, setNodeRef: setDroppableRef } = useDroppable({
    id: `folder-${node.id}`,
    data: { type: "folder", id: node.id, accepts: ["file", "folder"] },
    disabled: !node.is_folder,
  });

  const {
    attributes,
    listeners,
    setNodeRef: setDraggableRef,
    transform,
    isDragging,
  } = useDraggable({
    id: `item-${node.id}`,
    data: { type: node.is_folder ? "folder" : "file", id: node.id, parent_id: node.parent },
  });

  const style = transform
    ? {
        transform: `translate3d(${transform.x}px, ${transform.y}px, 0)`,
        opacity: isDragging ? 0.5 : 1,
      }
    : undefined;

  return (
    <div
      ref={setDroppableRef}
      className={`group transition-all ${
        isOver && node.is_folder ? "ring-2 ring-accent rounded-lg bg-accent/5" : ""
      }`}
    >
      <div
        ref={setDraggableRef}
        style={style}
        {...attributes}
        {...listeners}
        className={`flex items-center gap-2 px-2 py-1.5 rounded-lg cursor-grab active:cursor-grabbing
          hover:bg-black/5 dark:hover:bg-white/5 transition-colors
          ${isDragging ? "shadow-lg" : ""}`}
      >
        <span className="text-muted dark:text-[#a0988c] text-xs font-mono w-6 text-right shrink-0">
          {depth > 0 ? "└─" : ""}
        </span>

        {node.is_folder ? (
          <Folder className="w-4 h-4 text-amber-500 shrink-0" />
        ) : (
          <FileText className="w-4 h-4 text-blue-500 shrink-0" />
        )}

        <span className="text-sm truncate flex-1">{node.name}</span>

        <button
          onClick={(e) => {
            e.stopPropagation();
            onDelete(node.id);
          }}
          className="opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded hover:bg-red-100 dark:hover:bg-red-900/30"
          title="Delete"
        >
          <Trash2 className="w-3.5 h-3.5 text-red-500" />
        </button>
      </div>

      {node.is_folder && node.children?.length > 0 && (
        <div className="ml-4 border-l border-black/10 dark:border-[#2e2924] pl-2">
          {node.children.map((child) => (
            <FolderTreeItem key={child.id} node={child} depth={depth + 1} onDelete={onDelete} />
          ))}
        </div>
      )}
    </div>
  );
}
