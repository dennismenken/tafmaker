<script lang="ts">
	import type { Track } from '$lib/api';
	import { api } from '$lib/api';
	import { projectStore } from '$lib/stores';
	import { Package, Trash2 } from '@lucide/svelte';
	
	let { projectId, tracks }: { projectId: number; tracks: Track[] } = $props();
	
	let selectedTrackIds = $state<Set<number>>(new Set());
	let creatingGroup = $state(false);
	let autoGrouping = $state(false);
	let newGroupName = $state('');
	let showNameInput = $state(false);
	
	// Computed: all selected?
	let allSelected = $derived(tracks.length > 0 && selectedTrackIds.size === tracks.length);
	let someSelected = $derived(selectedTrackIds.size > 0);
	
	function toggleTrack(trackId: number) {
		const newSet = new Set(selectedTrackIds);
		if (newSet.has(trackId)) {
			newSet.delete(trackId);
		} else {
			newSet.add(trackId);
		}
		selectedTrackIds = newSet;
	}
	
	function toggleAll() {
		if (allSelected) {
			selectedTrackIds = new Set();
		} else {
			selectedTrackIds = new Set(tracks.map(t => t.id));
		}
	}
	
	function clearSelection() {
		selectedTrackIds = new Set();
	}
	
	async function handleDelete(trackId: number) {
		if (!confirm('Track wirklich löschen?')) return;
		
		try {
			await api.deleteTrack(projectId, trackId);
			selectedTrackIds.delete(trackId);
			selectedTrackIds = new Set(selectedTrackIds);
			await projectStore.refreshTracks(projectId);
		} catch (e) {
			alert('Fehler beim Löschen');
		}
	}
	
	function startCreateGroup() {
		showNameInput = true;
		newGroupName = `Gruppe ${projectStore.groups.length + 1}`;
	}
	
	async function handleCreateGroup() {
		if (!newGroupName.trim() || selectedTrackIds.size === 0) return;
		
		creatingGroup = true;
		try {
			await api.createGroup(projectId, newGroupName.trim(), Array.from(selectedTrackIds));
			selectedTrackIds = new Set();
			showNameInput = false;
			newGroupName = '';
			await projectStore.refreshGroups(projectId);
		} catch (e) {
			alert(e instanceof Error ? e.message : 'Fehler beim Erstellen');
		} finally {
			creatingGroup = false;
		}
	}
	
	function cancelCreateGroup() {
		showNameInput = false;
		newGroupName = '';
	}
	
	function handleDragStart(e: DragEvent, track: Track) {
		if (!e.dataTransfer) return;
		
		// If the dragged track is selected, drag all selected tracks
		// Otherwise, just drag this one track
		let trackIds: number[];
		if (selectedTrackIds.has(track.id)) {
			trackIds = Array.from(selectedTrackIds);
		} else {
			trackIds = [track.id];
		}
		
		e.dataTransfer.setData('application/json', JSON.stringify({ trackIds }));
		e.dataTransfer.effectAllowed = 'move';
	}
	
	async function handleAutoGroupSingle() {
		autoGrouping = true;
		try {
			await api.autoGroupSingle(projectId);
			await projectStore.refreshGroups(projectId);
		} catch (e) {
			alert(e instanceof Error ? e.message : 'Fehler bei Auto-Gruppierung');
		} finally {
			autoGrouping = false;
		}
	}
</script>

<div class="track-list">
	<div class="list-header">
		<h2 class="section-title">Ungroupierte Tracks ({tracks.length})</h2>
		<div class="header-actions">
			{#if tracks.length > 0}
				<button 
					class="btn btn-secondary btn-sm btn-icon"
					onclick={handleAutoGroupSingle}
					disabled={autoGrouping}
					title="Erstellt für jede Datei eine eigene Gruppe"
				>
					{#if autoGrouping}
						...
					{:else}
						<Package size={14} />
						<span>Jede als Gruppe</span>
					{/if}
				</button>
			{/if}
			<button class="btn btn-ghost btn-sm" onclick={toggleAll}>
				{allSelected ? 'Auswahl aufheben' : 'Alle auswählen'}
			</button>
		</div>
	</div>
	
	{#if someSelected}
		<div class="action-bar">
			<span class="selection-count">{selectedTrackIds.size} ausgewählt</span>
			
			{#if showNameInput}
				<div class="name-input-row">
					<input
						type="text"
						bind:value={newGroupName}
						placeholder="Gruppenname"
						onkeydown={(e) => e.key === 'Enter' && handleCreateGroup()}
					/>
					<button 
						class="btn btn-primary btn-sm"
						onclick={handleCreateGroup}
						disabled={creatingGroup || !newGroupName.trim()}
					>
						{creatingGroup ? '...' : 'Erstellen'}
					</button>
					<button class="btn btn-ghost btn-sm" onclick={cancelCreateGroup}>
						Abbrechen
					</button>
				</div>
			{:else}
				<button class="btn btn-primary btn-sm" onclick={startCreateGroup}>
					+ Neue Gruppe erstellen
				</button>
				<button class="btn btn-ghost btn-sm" onclick={clearSelection}>
					Auswahl aufheben
				</button>
			{/if}
		</div>
	{/if}
	
	<p class="hint">Wähle Tracks aus und erstelle eine Gruppe, oder ziehe sie per Drag & Drop in eine bestehende Gruppe</p>
	
	{#if tracks.length === 0}
		<div class="empty-state">
			<p>Keine ungruppierten Tracks vorhanden.</p>
		</div>
	{:else}
		<div class="tracks">
			{#each tracks as track, index (track.id)}
				<div 
					class="track-item"
					class:selected={selectedTrackIds.has(track.id)}
					draggable="true"
					ondragstart={(e) => handleDragStart(e, track)}
					role="listitem"
				>
					<input
						type="checkbox"
						checked={selectedTrackIds.has(track.id)}
						onchange={() => toggleTrack(track.id)}
						onclick={(e) => e.stopPropagation()}
						class="track-checkbox"
					/>
					<span class="track-number">{index + 1}.</span>
					<span class="track-name" title={track.original_filename}>
						{track.display_name}
					</span>
					<span class="track-filename">{track.original_filename}</span>
					<button 
						class="delete-btn"
						onclick={() => handleDelete(track.id)}
						title="Löschen"
					>
						<Trash2 size={14} />
					</button>
				</div>
			{/each}
		</div>
	{/if}
</div>

<style>
	.list-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 12px;
		gap: 12px;
	}
	
	.header-actions {
		display: flex;
		align-items: center;
		gap: 8px;
	}
	
	.btn-icon {
		display: inline-flex;
		align-items: center;
		gap: 6px;
	}
	
	.section-title {
		font-size: 18px;
		font-weight: 600;
	}
	
	.hint {
		font-size: 12px;
		color: var(--color-text-dim);
		margin-bottom: 12px;
	}
	
	.action-bar {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 12px 16px;
		background: var(--color-primary-muted);
		border: 1px solid var(--color-primary);
		border-radius: var(--radius-md);
		margin-bottom: 12px;
		flex-wrap: wrap;
	}
	
	.selection-count {
		font-weight: 500;
		color: var(--color-primary);
	}
	
	.name-input-row {
		display: flex;
		align-items: center;
		gap: 8px;
		flex: 1;
	}
	
	.name-input-row input {
		flex: 1;
		max-width: 200px;
		padding: 6px 10px;
		font-size: 13px;
	}
	
	.empty-state {
		text-align: center;
		padding: 40px 20px;
		color: var(--color-text-muted);
	}
	
	.tracks {
		display: flex;
		flex-direction: column;
		gap: 4px;
		max-height: 400px;
		overflow-y: auto;
	}
	
	.track-item {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 10px 14px;
		background: var(--color-bg-dark);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-md);
		transition: all var(--transition-fast);
		cursor: grab;
	}
	
	.track-item:active {
		cursor: grabbing;
	}
	
	.track-item:hover {
		background: var(--color-bg-lighter);
	}
	
	.track-item.selected {
		background: var(--color-primary-muted);
		border-color: var(--color-primary);
	}
	
	.track-checkbox {
		width: 18px;
		height: 18px;
		cursor: pointer;
		accent-color: var(--color-primary);
	}
	
	.track-number {
		color: var(--color-text-dim);
		font-size: 12px;
		min-width: 28px;
	}
	
	.track-name {
		flex: 1;
		font-weight: 500;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	
	.track-filename {
		font-size: 11px;
		color: var(--color-text-dim);
		max-width: 200px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	
	.delete-btn {
		width: 28px;
		height: 28px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		border-radius: var(--radius-sm);
		font-size: 12px;
		opacity: 0;
		transition: opacity var(--transition-fast);
	}
	
	.track-item:hover .delete-btn {
		opacity: 1;
	}
	
	.delete-btn:hover {
		background: rgba(255, 71, 87, 0.2);
	}
</style>
