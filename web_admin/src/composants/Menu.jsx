import { useState } from 'react';
import { Plus, Pencil, Trash2, Check, X } from 'lucide-react';
import { api } from '../api';

const CATEGORIES = [
  { valeur: 'entree', label: 'Entrées' },
  { valeur: 'plat', label: 'Plats' },
  { valeur: 'dessert', label: 'Desserts' },
  { valeur: 'boisson', label: 'Boissons' },
];
const NOUVEAU = { nom: '', description: '', prix: '', categorie: 'plat', disponible: true };

// Ligne en mode edition (ajout ou modification d'un plat)
function EditionPlat({ initial, onValider, onAnnuler }) {
  const [p, setP] = useState(initial);
  const champ = (nom) => ({ value: p[nom] ?? '', onChange: (e) => setP({ ...p, [nom]: e.target.value }) });
  const valider = (e) => {
    e.preventDefault();
    onValider({ ...p, nom: p.nom.trim(), description: p.description?.trim() || null, prix: Number(p.prix).toFixed(2) });
  };
  return (
    <tr>
      <td colSpan={5}>
        <form onSubmit={valider} style={{ display: 'grid', gridTemplateColumns: '2fr 3fr 100px 130px auto', gap: 8, alignItems: 'center' }}>
          <input required autoFocus placeholder="Nom du plat" maxLength={120} {...champ('nom')} />
          <input placeholder="Description (facultatif)" maxLength={500} {...champ('description')} />
          <input required type="number" min="0.01" step="0.01" placeholder="Prix €" {...champ('prix')} />
          <select {...champ('categorie')}>
            {CATEGORIES.map((c) => <option key={c.valeur} value={c.valeur}>{c.label.slice(0, -1)}</option>)}
          </select>
          <div style={{ display: 'flex', gap: 6 }}>
            <button type="submit" className="icone principal" title="Valider"><Check size={14} /></button>
            <button type="button" className="icone" title="Annuler" onClick={onAnnuler}><X size={14} /></button>
          </div>
        </form>
      </td>
    </tr>
  );
}

function Menu({ resto, setResto, setErreur }) {
  const [edition, setEdition] = useState(null); // id du plat edite, 'nouveau' ou null

  const action = async (fn) => {
    setErreur('');
    try { await fn(); } catch (e) { setErreur(e.message); }
  };

  const ajouter = (plat) => action(async () => {
    const { id } = await api.ajouterPlat(resto.id, plat);
    setResto((r) => ({ ...r, menu: [...r.menu, { ...plat, id }] }));
    setEdition(null);
  });

  const modifier = (id, plat) => action(async () => {
    await api.modifierPlat(resto.id, id, plat);
    setResto((r) => ({ ...r, menu: r.menu.map((p) => (p.id === id ? { ...plat, id } : p)) }));
    setEdition(null);
  });

  const supprimer = (plat) => {
    if (!window.confirm(`Retirer « ${plat.nom} » du menu ?`)) return;
    action(async () => {
      await api.supprimerPlat(resto.id, plat.id);
      setResto((r) => ({ ...r, menu: r.menu.filter((p) => p.id !== plat.id) }));
    });
  };

  const basculer = (plat) => action(async () => {
    await api.disponibilite(resto.id, plat.id, !plat.disponible);
    setResto((r) => ({ ...r, menu: r.menu.map((p) => (p.id === plat.id ? { ...p, disponible: !p.disponible } : p)) }));
  });

  return (
    <div className="carte">
      <div className="entete-carte">
        <h2>Menu <span className="discret" style={{ fontWeight: 400 }}>({resto.menu.length} plats)</span></h2>
        <button onClick={() => setEdition('nouveau')} disabled={edition === 'nouveau'}><Plus size={14} /> Ajouter un plat</button>
      </div>
      <table>
        <thead><tr><th>Plat</th><th>Prix</th><th>Disponible</th><th></th><th></th></tr></thead>
        <tbody>
          {edition === 'nouveau' && <EditionPlat initial={NOUVEAU} onValider={ajouter} onAnnuler={() => setEdition(null)} />}
          {CATEGORIES.map(({ valeur, label }) => {
            const plats = resto.menu.filter((p) => p.categorie === valeur);
            if (!plats.length) return null;
            return [
              <tr key={valeur}><td colSpan={5} style={{ background: '#f8f9fa', fontWeight: 600, fontSize: '.85rem' }}>{label}</td></tr>,
              ...plats.map((p) => edition === p.id ? (
                <EditionPlat key={p.id} initial={{ ...p, prix: Number(p.prix).toFixed(2) }} onValider={(x) => modifier(p.id, x)} onAnnuler={() => setEdition(null)} />
              ) : (
                <tr key={p.id} style={{ opacity: p.disponible ? 1 : 0.6 }}>
                  <td>
                    <strong>{p.nom}</strong>
                    {p.description && <div className="discret" style={{ fontSize: '.85rem' }}>{p.description}</div>}
                  </td>
                  <td>{Number(p.prix).toFixed(2)} €</td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <button className={'interrupteur' + (p.disponible ? ' actif' : '')} title="Disponible / rupture" onClick={() => basculer(p)} />
                      {!p.disponible && <span className="badge orange">rupture</span>}
                    </div>
                  </td>
                  <td></td>
                  <td className="actions">
                    <button className="icone" title="Modifier" onClick={() => setEdition(p.id)}><Pencil size={14} /></button>
                    <button className="icone danger" title="Retirer du menu" onClick={() => supprimer(p)}><Trash2 size={14} /></button>
                  </td>
                </tr>
              )),
            ];
          })}
          {!resto.menu.length && edition !== 'nouveau' && (
            <tr><td colSpan={5} className="discret">Menu vide : les clients ne peuvent rien commander.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

export default Menu;
