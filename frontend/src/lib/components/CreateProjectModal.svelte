<script lang="ts">
	import { goto } from '$app/navigation';
	import { projectStore } from '$lib/stores';
	
	let { onclose }: { onclose: () => void } = $props();
	
	let name = $state('');
	let description = $state('');
	let creating = $state(false);
	let error = $state<string | null>(null);
	
	async function handleSubmit(e: Event) {
		e.preventDefault();
		
		if (!name.trim()) {
			error = 'Bitte gib einen Namen ein';
			return;
		}
		
		creating = true;
		error = null;
		
		try {
			const project = await projectStore.createProject(name.trim(), description.trim() || undefined);
			goto(`/project/${project.id}`);
		} catch (e) {
			error = e instanceof Error ? e.message : 'Fehler beim Erstellen';
		} finally {
			creating = false;
		}
	}
	
	function handleBackdropClick(e: MouseEvent) {
		if (e.target === e.currentTarget) {
			onclose();
		}
	}
	
	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			onclose();
		}
	}
</script>

<svelte:window onkeydown={handleKeydown} />

<!-- svelte-ignore a11y_click_events_have_key_events a11y_no_static_element_interactions -->
<div class="modal-backdrop" onclick={handleBackdropClick}>
	<div class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
		<div class="modal-header">
			<h2 id="modal-title">Neues Projekt erstellen</h2>
			<button class="close-btn" onclick={onclose} aria-label="Schließen">×</button>
		</div>
		
		<form onsubmit={handleSubmit}>
			<div class="form-group">
				<label for="name">Projektname *</label>
				<input
					id="name"
					type="text"
					bind:value={name}
					placeholder="z.B. LEGO Ninjago Staffel 1"
					autofocus
				/>
			</div>
			
			<div class="form-group">
				<label for="description">Beschreibung (optional)</label>
				<textarea
					id="description"
					bind:value={description}
					placeholder="Kurze Beschreibung des Projekts..."
					rows="3"
				></textarea>
			</div>
			
			{#if error}
				<div class="error-message">{error}</div>
			{/if}
			
			<div class="modal-actions">
				<button type="button" class="btn btn-secondary" onclick={onclose}>
					Abbrechen
				</button>
				<button type="submit" class="btn btn-primary" disabled={creating}>
					{creating ? 'Wird erstellt...' : 'Projekt erstellen'}
				</button>
			</div>
		</form>
	</div>
</div>

<style>
	.modal-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.7);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 1000;
		padding: 20px;
		animation: fadeIn 0.2s ease-out;
	}
	
	.modal {
		background: var(--color-bg);
		border: 1px solid var(--color-border);
		border-radius: var(--radius-xl);
		width: 100%;
		max-width: 480px;
		padding: 24px;
		animation: fadeIn 0.3s ease-out;
	}
	
	.modal-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 24px;
	}
	
	.modal-header h2 {
		font-size: 20px;
		font-weight: 600;
	}
	
	.close-btn {
		width: 32px;
		height: 32px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		color: var(--color-text-muted);
		font-size: 24px;
		border-radius: var(--radius-sm);
	}
	
	.close-btn:hover {
		background: var(--color-bg-lighter);
		color: var(--color-text);
	}
	
	.form-group {
		margin-bottom: 20px;
	}
	
	.form-group label {
		display: block;
		font-size: 14px;
		font-weight: 500;
		margin-bottom: 8px;
		color: var(--color-text-muted);
	}
	
	.form-group input,
	.form-group textarea {
		width: 100%;
	}
	
	.form-group textarea {
		resize: vertical;
		min-height: 80px;
	}
	
	.error-message {
		padding: 12px;
		background: rgba(255, 71, 87, 0.1);
		border: 1px solid var(--color-error);
		border-radius: var(--radius-md);
		color: var(--color-error);
		font-size: 14px;
		margin-bottom: 20px;
	}
	
	.modal-actions {
		display: flex;
		gap: 12px;
		justify-content: flex-end;
	}
</style>

