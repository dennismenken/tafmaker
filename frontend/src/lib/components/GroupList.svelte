<script lang="ts">
	import type { TrackGroup } from '$lib/api';
	import { api } from '$lib/api';
	import { projectStore } from '$lib/stores';
	import GroupItem from './GroupItem.svelte';
	
	let { projectId, groups }: { projectId: number; groups: TrackGroup[] } = $props();
	
	let draggedGroupId = $state<number | null>(null);
	let dropTargetId = $state<number | null>(null);
	
	function handleDragStart(groupId: number) {
		draggedGroupId = groupId;
	}
	
	function handleDragOver(e: DragEvent, groupId: number) {
		e.preventDefault();
		if (draggedGroupId !== groupId) {
			dropTargetId = groupId;
		}
	}
	
	function handleDragLeave() {
		dropTargetId = null;
	}
	
	async function handleDrop(e: DragEvent, targetGroupId: number) {
		e.preventDefault();
		dropTargetId = null;
		
		if (draggedGroupId === null || draggedGroupId === targetGroupId) {
			draggedGroupId = null;
			return;
		}
		
		// Calculate new order
		const currentOrder = groups.map(g => g.id);
		const draggedIndex = currentOrder.indexOf(draggedGroupId);
		const targetIndex = currentOrder.indexOf(targetGroupId);
		
		// Remove dragged item and insert at new position
		currentOrder.splice(draggedIndex, 1);
		currentOrder.splice(targetIndex, 0, draggedGroupId);
		
		draggedGroupId = null;
		
		// Update via API
		try {
			await api.reorderGroups(projectId, currentOrder);
			await projectStore.refreshGroups(projectId);
		} catch (e) {
			console.error('Reorder failed:', e);
		}
	}
	
	function handleDragEnd() {
		draggedGroupId = null;
		dropTargetId = null;
	}
</script>

<div class="group-list">
	<div class="list-header">
		<h2 class="section-title">Gruppen ({groups.length})</h2>
		<p class="hint">Ziehe Gruppen um sie zu sortieren</p>
	</div>
	
	{#if groups.length === 0}
		<div class="empty-state">
			<p>Noch keine Gruppen erstellt.</p>
			<p class="text-muted">Lade Dateien hoch und wende ein Regex-Pattern an.</p>
		</div>
	{:else}
		<div class="groups">
			{#each groups as group (group.id)}
				<div
					class="group-wrapper"
					class:dragging={draggedGroupId === group.id}
					class:drop-target={dropTargetId === group.id}
					draggable="true"
					ondragstart={() => handleDragStart(group.id)}
					ondragover={(e) => handleDragOver(e, group.id)}
					ondragleave={handleDragLeave}
					ondrop={(e) => handleDrop(e, group.id)}
					ondragend={handleDragEnd}
					role="listitem"
				>
					<GroupItem {group} {projectId} />
				</div>
			{/each}
		</div>
	{/if}
</div>

<style>
	.list-header {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		margin-bottom: 16px;
	}
	
	.section-title {
		font-size: 18px;
		font-weight: 600;
	}
	
	.hint {
		font-size: 12px;
		color: var(--color-text-dim);
	}
	
	.empty-state {
		text-align: center;
		padding: 40px 20px;
		color: var(--color-text-muted);
	}
	
	.groups {
		display: flex;
		flex-direction: column;
		gap: 12px;
	}
	
	.group-wrapper {
		cursor: grab;
		transition: all var(--transition-fast);
	}
	
	.group-wrapper:active {
		cursor: grabbing;
	}
	
	.group-wrapper.dragging {
		opacity: 0.5;
	}
	
	.group-wrapper.drop-target {
		transform: translateY(4px);
	}
	
	.group-wrapper.drop-target::before {
		content: '';
		display: block;
		height: 3px;
		background: var(--color-primary);
		border-radius: 2px;
		margin-bottom: 8px;
	}
</style>

