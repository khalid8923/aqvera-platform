"use client";

import { useCallback, useState } from "react";
import { cn } from "@/lib/cn";
import {
  FolderIcon,
  FileTextIcon,
  PlusIcon,
  TrashIcon,
  EditIcon,
  ChevronRightIcon,
  ChevronDownIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";
import { Field } from "@/components/Field";
import type { IDEFile, IDEFolder, IDEWorkspace } from "@/lib/ide";
import {
  addFile,
  countDirtyFiles,
  isPathSafe,
  isRestrictedPath,
  parentPath,
  removeFile,
  renameFile,
} from "@/lib/ide";

interface NodeLabelProps {
  node: IDEFile | IDEFolder;
  isFile: boolean;
  selected: boolean;
  onSelect: () => void;
}

function NodeLabel({ node, isFile, selected, onSelect }: NodeLabelProps) {
  return (
    <div
      onClick={onSelect}
      className={cn(
        "flex items-center gap-2 rounded-md px-2 py-1.5 text-sm cursor-pointer select-none transition-colors",
        selected ? "bg-baby-blue/20 text-baby-blue-deef" : "text-ink hover:bg-surface-secondary",
      )}
      role="option"
      aria-selected={selected}
    >
      {isFile ? (
        <FileTextIcon size={14} className={cn("shrink-0", node.dirty ? "text-orange-deef" : "text-muted")} />
      ) : (
        <FolderIcon size={14} className="shrink-0 text-muted" />
      )}
      <span className="truncate min-w-0">{node.name}</span>
      {isFile && node.dirty && <span className="ml-1 inline-block h-2 w-2 rounded-full bg-orange-deef" aria-label="unsaved changes" />}
    </div>
  );
}

interface FolderNodeProps {
  folder: IDEFolder;
  workspace: IDEWorkspace;
  depth: number;
  open: boolean;
  selectedPath: string | null;
  onOpenFile: (path: string) => void;
  onSetContent: (path: string, content: string) => void;
  onActiveFileChange: (path: string | null) => void;
  onCreateFile: (folderPath: string) => void;
  onCreateFolder: (folderPath: string) => void;
  onRename: (oldPath: string, newPath: string) => void;
  onDelete: (path: string, isFile: boolean) => void;
  onToggleFolder: (path: string) => void;
  onChange: () => void;
}

function FolderNode({
  folder,
  workspace,
  depth,
  open,
  selectedPath,
  onOpenFile,
  onSetContent,
  onActiveFileChange,
  onCreateFile,
  onCreateFolder,
  onRename,
  onDelete,
  onToggleFolder,
  onChange,
}: FolderNodeProps) {
  const [renamingPath, setRenamingPath] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");

  const files = folder.children.filter((c): c is IDEFile => c.id.startsWith("file:"));
  const subFolders = folder.children.filter((c): c is IDEFolder => c.id.startsWith("folder:"));

  const commit = useCallback(() => onChange(), [onChange]);

  const handleDeleteFile = (file: IDEFile) => {
    if (window.confirm(`Delete "${file.name}"? This cannot be undone.`)) {
      removeFile(workspace, file.path);
      commit();
      onDelete(file.path, true);
    }
  };

  const handleDeleteFolder = () => {
    if (window.confirm(`Delete folder "${folder.name}" and all contents?`)) {
      onDelete(folder.path, false);
      commit();
    }
  };

  return (
    <div className="ml-2 border-l border-border/30">
      <div className="flex items-center gap-2 mb-1">
        <button
          onClick={() => onToggleFolder(folder.path)}
          className="flex-shrink-0 p-1 text-muted hover:text-ink"
          aria-label={open ? "Collapse folder" : "Expand folder"}
        >
          {open ? <ChevronDownIcon size={14} /> : <ChevronRightIcon size={14} />}
        </button>
        <span className={cn("flex items-center gap-1 text-xs font-medium", depth === 0 ? "text-ink font-semibold" : "text-muted")}>
          <FolderIcon size={13} />
          {folder.name}
        </span>
        <div className="ml-auto flex items-center gap-1">
          <Button variant="ghost" size="icon" onClick={() => onCreateFolder(folder.path)} title="New folder">
            <PlusIcon size={12} />
          </Button>
          <Button variant="ghost" size="icon" onClick={() => onCreateFile(folder.path)} title="New file">
            <FileTextIcon size={12} />
          </Button>
          {renamingPath === folder.path ? null : (
            <Button variant="ghost" size="icon" onClick={() => { setRenameValue(folder.name); setRenamingPath(folder.path); }} title="Rename folder">
              <EditIcon size={12} />
            </Button>
          )}
          {depth > 0 && renamingPath !== folder.path && (
            <Button variant="ghost" size="icon" onClick={handleDeleteFolder} title="Delete folder">
              <TrashIcon size={12} />
            </Button>
          )}
        </div>
      </div>

      {renamingPath === folder.path && (
        <Field id={`rename-folder-${folder.path}`} label="Folder name">
          {({ id, ...props }) => (
            <input
              id={id}
              autoFocus
              defaultValue={renameValue}
              className="w-full text-sm"
              onChange={(e) => setRenameValue(e.target.value)}
              onBlur={() => { setRenamingPath(null); }}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  const trimmed = renameValue.trim();
                  if (trimmed && trimmed !== folder.name) {
                    const newPath = parentPath(folder.path) ? `${parentPath(folder.path)}/${trimmed}` : trimmed;
                    onRename(folder.path, newPath);
                    commit();
                  }
                  setRenamingPath(null);
                }
                if (e.key === "Escape") { setRenamingPath(null); }
              }}
              {...props}
            />
          )}
        </Field>
      )}

      {open &&
        <div className="mt-1 space-y-0.5">
          {subFolders.map((sub) => (
            <FolderNode
              key={sub.path}
              folder={sub}
              workspace={workspace}
              depth={depth + 1}
              open={false}
              selectedPath={selectedPath}
              onOpenFile={onOpenFile}
              onSetContent={onSetContent}
              onActiveFileChange={onActiveFileChange}
              onCreateFile={onCreateFile}
              onCreateFolder={onCreateFolder}
              onRename={onRename}
              onDelete={onDelete}
              onToggleFolder={onToggleFolder}
              onChange={commit}
            />
          ))}
          {files.map((file) => {
            const selected = file.path === selectedPath;
            const restricted = isRestrictedPath(file.path);
            return (
              <div key={file.path} className="group">
                <NodeLabel
                  node={file}
                  isFile
                  selected={selected}
                  onSelect={() => {
                    if (restricted) return;
                    onOpenFile(file.path);
                  }}
                />
                <div className="ml-auto flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => { setRenameValue(file.name); setRenamingPath(file.path); }}
                    title="Rename file"
                    disabled={restricted}
                  >
                    <EditIcon size={12} />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    onClick={() => handleDeleteFile(file)}
                    title="Delete file"
                    disabled={restricted}
                  >
                    <TrashIcon size={12} />
                  </Button>
                </div>
                {renamingPath === file.path && (
                  <Field id={`rename-file-${file.path}`} label="File name">
                    {({ id, ...props }) => (
                      <input
                        id={id}
                        autoFocus
                        defaultValue={renameValue}
                        className="w-full text-sm"
                        onChange={(e) => setRenameValue(e.target.value)}
                        onBlur={() => { setRenamingPath(null); }}
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.preventDefault();
                            const trimmed = renameValue.trim();
                            if (trimmed && trimmed !== file.name) {
                              const ext = file.name.slice(file.name.lastIndexOf("."));
                              const base = trimmed.includes(".") ? trimmed : trimmed + ext;
                              const newPath = parentPath(file.path) ? `${parentPath(file.path)}/${base}` : base;
                              onRename(file.path, newPath);
                              commit();
                            }
                            setRenamingPath(null);
                          }
                          if (e.key === "Escape") setRenamingPath(null);
                        }}
                        {...props}
                      />
                    )}
                  </Field>
                )}
              </div>
            );
          })}
        </div>}
    </div>
  );
}

interface FileExplorerProps {
  workspace: IDEWorkspace;
  onChange: () => void;
  onOpenFile: (path: string) => void;
  onSetContent: (path: string, content: string) => void;
  onActiveFileChange: (path: string | null) => void;
  className?: string;
}

export function FileExplorer({
  workspace,
  onChange,
  onOpenFile,
  onSetContent,
  onActiveFileChange,
  className,
}: FileExplorerProps) {
  const [openFolders, setOpenFolders] = useState<Set<string>>(new Set([""]));
  const [creatingFile, setCreatingFile] = useState<string | null>(null);
  const [creatingFolder, setCreatingFolder] = useState<string | null>(null);
  const [createValue, setCreateValue] = useState("");
  const [newFileFolder, setNewFileFolder] = useState<string | null>(null);

  const selectedPath = workspace.activeFileId ?? null;

  const toggleFolder = useCallback((path: string) => {
    setOpenFolders((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });
  }, []);

  const handleCreateFile = useCallback((folderPath: string) => {
    setNewFileFolder(folderPath);
    setCreateValue("");
    setCreatingFile(true);
  }, []);

  const handleCreateFolder = useCallback((folderPath: string) => {
    setCreatingFolder(folderPath);
    setCreateValue("");
  }, []);

  const commit = useCallback(() => onChange(), [onChange]);

  const handleSubmitCreate = useCallback(() => {
    if (!createValue.trim()) return;
    if (creatingFile && newFileFolder !== null) {
      const path = `${newFileFolder}/${createValue.trim()}`;
      if (!isPathSafe(path)) return;
      try {
        const file = addFile(workspace, path, "");
        onOpenFile(file.path);
        onSetContent(file.path, file.content);
        onActiveFileChange(file.path);
        commit();
      } catch (err) {
        window.alert(err instanceof Error ? err.message : "Could not create file.");
      }
    } else if (creatingFolder) {
      const path = creatingFolder ? `${creatingFolder}/${createValue.trim()}` : createValue.trim();
      if (!isPathSafe(path)) return;
      setOpenFolders((prev) => new Set([...prev, path]));
      commit();
    }
    setCreatingFile(false);
    setCreatingFolder(false);
    setNewFileFolder(null);
    setCreateValue("");
  }, [creatingFile, creatingFolder, newFileFolder, createValue, workspace, onOpenFile, onSetContent, onActiveFileChange, commit]);

  return (
    <div className={cn("flex flex-col h-full border-r border-border bg-surface", className)}>
      <div className="flex items-center gap-2 px-3 py-2 border-b border-border bg-surface-secondary/50">
        <FolderIcon size={16} className="text-muted" />
        <span className="font-semibold text-ink truncate min-w-0">{workspace.name}</span>
        <span className="ml-auto text-[10px] font-medium text-muted">{countDirtyFiles(workspace)} unsaved</span>
      </div>

      <div className="flex-1 overflow-y-auto p-1">
        <FolderNode
          folder={workspace.root}
          workspace={workspace}
          depth={0}
          open={openFolders.has("")}
          selectedPath={selectedPath}
          onOpenFile={(path) => {
            const file = workspace.files[path];
            if (file) {
              onOpenFile(path);
              onSetContent(path, file.content);
              onActiveFileChange(path);
            }
          }}
          onSetContent={onSetContent}
          onActiveFileChange={onActiveFileChange}
          onCreateFile={handleCreateFile}
          onCreateFolder={handleCreateFolder}
          onRename={renameFile}
          onDelete={removeFile}
          onToggleFolder={toggleFolder}
          onChange={commit}
        />
      </div>

      <div className="border-t border-border p-2">
        {creatingFile || creatingFolder ? (
          <Field id="ide-create-name" label="Name">
            {({ id, ...props }) => (
              <input
                id={id}
                autoFocus
                defaultValue={createValue}
                placeholder={creatingFile ? "e.g. main.py" : "e.g. src"}
                className="w-full text-sm"
                onChange={(e) => setCreateValue(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") { e.preventDefault(); handleSubmitCreate(); }
                  if (e.key === "Escape") { setCreatingFile(false); setCreatingFolder(false); setCreateValue(""); }
                }}
                {...props}
              />
            )}
          </Field>
        ) : (
          <div className="flex gap-1">
            <Button variant="secondary" size="sm" onClick={() => handleCreateFile("")} disabled={creatingFolder}>
              <PlusIcon size={12} /> File
            </Button>
            <Button variant="secondary" size="sm" onClick={() => handleCreateFolder("")} disabled={creatingFile}>
              <PlusIcon size={12} /> Folder
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
