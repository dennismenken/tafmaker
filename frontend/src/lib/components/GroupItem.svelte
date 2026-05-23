<script lang="ts">
	import type { TrackGroup } from '$lib/api';
	import { api } from '$lib/api';
	import { projectStore } from '$lib/stores';
	import { Pencil, Trash2, Download, X, GripVertical, ChevronRight } from '@lucide/svelte';
	
	let { group, projectId }: { group: TrackGroup; projectId: number } = $props();
	
	let expanded = $state(false);
	let editing = $state(false);
	let editName = $state(group.name);
	let isDragOver = $state(false);
	
	async function handleRename() {
		if (!editName.trim() || editName === group.name) {
			editing = false;
			editName = group.name;
			return;
		}
		
		try {
			await api.updateGroup(projectId, group.id, { name: editName.trim() });
			await projectStore.refreshGroups(projectId);
		} catch (e) {
			editName = group.name;
		}
		editing = false;
	}
	
	async function handleDelete() {
		if (!confirm(`Gruppe "${group.name}" wirklich löschen? Die Tracks bleiben erhalten.`)) {
			return;
		}
		
		try {
			await api.deleteGroup(projectId, group.id);
			await projectStore.refreshGroups(projectId);
		} catch (e) {
			alert('Fehler beim Löschen');
		}
	}
	
	async function handleRemoveTrack(trackId: number) {
		try {
			await api.removeTrackFromGroup(projectId, group.id, trackId);
			await projectStore.refreshGroups(projectId);
		} catch (e) {
			alert('Fehler beim Entfernen');
		}
	}
	
	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Enter') {
			handleRename();
		} else if (e.key === 'Escape') {
			editing = false;
			editName = group.name;
		}
	}
	
	function handleDragOver(e: DragEvent) {
		e.preventDefault();
		if (e.dataTransfer) {
			e.dataTransfer.dropEffect = 'move';
		}
		isDragOver = true;
	}
	
	function handleDragLeave() {
		isDragOver = false;
	}
	
	async function handleDrop(e: DragEvent) {
		e.preventDefault();
		isDragOver = false;
		
		if (!e.dataTransfer) return;
		
		const data = e.dataTransfer.getData('application/json');
		if (!data) return;
		
		try {
			const { trackIds } = JSON.parse(data) as { trackIds: number[] };
			if (trackIds && trackIds.length > 0) {
				await api.addTracksToGroup(projectId, group.id, trackIds);
				await projectStore.refreshGroups(projectId);
			}
		} catch (err) {
			console.error('Drop error:', err);
		}
	}
</script>

<div 
	class="group-item"
	class:drag-over={isDragOver}
	ondragover={handleDragOver}
	ondragleave={handleDragLeave}
	ondrop={handleDrop}
	role="region"
>
	<div class="group-header" onclick={() => expanded = !expanded} role="button" tabindex="0" onkeydown={(e) => e.key === 'Enter' && (expanded = !expanded)}>
		<span class="drag-handle"><GripVertical size={14} /></span>
		
		<span class="expand-icon" class:expanded><ChevronRight size={14} /></span>
		
		{#if editing}
			<!-- svelte-ignore a11y_autofocus -->
			<input
				type="text"
				bind:value={editName}
				onblur={handleRename}
				onkeydown={handleKeydown}
				onclick={(e) => e.stopPropagation()}
				class="edit-input"
				autofocus
			/>
		{:else}
			<span class="group-name">{group.name}</span>
		{/if}
		
		<span class="track-count">{group.tracks.length} Tracks</span>
		
		<div class="group-actions">
			<button 
				class="action-btn"
				onclick={(e) => { e.stopPropagation(); editing = true; }}
				title="Umbenennen"
			>
				<Pencil size={14} />
			</button>
			<button 
				class="action-btn delete"
				onclick={(e) => { e.stopPropagation(); handleDelete(); }}
				title="Löschen"
			>
				<Trash2 size={14} />
			</button>
		</div>
	</div>
	
	{#if isDragOver}
		<div class="drop-indicator">
			<Download size={16} />
			<span>Tracks hier ablegen</span>
		</div>
	{/if}
	
	{#if expanded}
		<div class="track-list">
			{#each group.tracks as track, index (track.id)}
				<div class="track-item">
					<span class="track-number">{index + 1}.</span>
					<span class="track-name" title={track.original_filename}>
						{track.display_name}
					</span>
					<button
						class="remove-btn"
						onclick={() => handleRemoveTrack(track.id)}
						title="Aus Gruppe entfernen"
					>
						<X size={14} />
					</button>
				</div>
			{/each}
		</div>
	{/if}
</div>

<style>
	.group-item {
		background: var(--color-bg-dark);
		border: 2px solid var(--color-border);
		border-radius: var(--radius-md);
		overflow: hidden;
		transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
	}
	
	.group-item.drag-over {
		border-color: var(--color-primary);
		box-shadow: 0 0 0 3px var(--color-primary-muted);
	}
	
	.group-header {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 12px 16px;
		cursor: pointer;
		transition: background var(--transition-fast);
	}
	
	.group-header:hover {
		background: var(--color-bg-lighter);
	}
	
	.drag-handle {
		display: flex;
		align-items: center;
		color: var(--color-text-dim);
		cursor: grab;
		user-select: none;
	}
	
	.expand-icon {
		display: flex;
		align-items: center;
		color: var(--color-text-dim);
		transition: transform var(--transition-fast);
	}
	
	.expand-icon.expanded {
		transform: rotate(90deg);
	}
	
	.group-name {
		flex: 1;
		font-weight: 500;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	
	.edit-input {
		flex: 1;
		padding: 4px 8px;
		font-size: 14px;
		background: var(--color-bg);
		border: 1px solid var(--color-primary);
	}
	
	.track-count {
		font-size: 12px;
		color: var(--color-text-dim);
		padding: 2px 8px;
		background: var(--color-bg-lighter);
		border-radius: 12px;
	}
	
	.group-actions {
		display: flex;
		gap: 4px;
		opacity: 0;
		transition: opacity var(--transition-fast);
	}
	
	.group-header:hover .group-actions {
		opacity: 1;
	}
	
	.action-btn {
		width: 28px;
		height: 28px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		border-radius: var(--radius-sm);
		font-size: 12px;
	}
	
	.action-btn:hover {
		background: var(--color-bg);
	}
	
	.action-btn.delete:hover {
		background: rgba(255, 71, 87, 0.2);
	}
	
	.drop-indicator {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 8px;
		padding: 16px;
		text-align: center;
		background: var(--color-primary-muted);
		border-top: 1px dashed var(--color-primary);
		color: var(--color-primary);
		font-weight: 500;
	}
	
	.track-list {
		border-top: 1px solid var(--color-border);
		max-height: 300px;
		overflow-y: auto;
	}
	
	.track-item {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 8px 16px 8px 52px;
		font-size: 13px;
		border-bottom: 1px solid var(--color-border);
		transition: background var(--transition-fast);
	}
	
	.track-item:last-child {
		border-bottom: none;
	}
	
	.track-item:hover {
		background: var(--color-bg-lighter);
	}
	
	.track-number {
		color: var(--color-text-dim);
		font-size: 12px;
		min-width: 24px;
	}
	
	.track-name {
		flex: 1;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		color: var(--color-text-muted);
	}
	
	.remove-btn {
		width: 24px;
		height: 24px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		border-radius: var(--radius-sm);
		font-size: 14px;
		color: var(--color-text-dim);
		opacity: 0;
		transition: all var(--transition-fast);
	}
	
	.track-item:hover .remove-btn {
		opacity: 1;
	}
	
	.remove-btn:hover {
		background: rgba(255, 71, 87, 0.2);
		color: var(--color-error);
	}
</style>
