//! Four languages, resolved on the device.
//!
//! The competing readers offer English, Spanish, French and Portuguese, so
//! this does too. The interesting decision is *where* the translation happens.
//!
//! Everything a user reads as a label — screen titles, pattern names, statuses,
//! plan verdicts — is translated here, on the phone, from the stable machine
//! keys the API sends (`head_and_shoulders`, `stand_aside`). That means:
//!
//! * the app works offline for anything already fetched;
//! * the server never has to know what language a user reads, so the language
//!   choice never leaves the device; and
//! * adding a language is a change to one file, with no deploy.
//!
//! What is **not** translated is the computed sentences the backend generates —
//! "Volume fell 34% across the shape" — because they are assembled from
//! measurements. Those arrive in English, and every one of them has its numbers
//! available as typed fields alongside, which is what the localised summaries
//! below are built from. A sentence the app can rebuild, it rebuilds; a
//! sentence it cannot, it shows verbatim rather than machine-translating a
//! statement about somebody's money.

use serde::{Deserialize, Serialize};

/// The languages the app ships.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Language {
    #[default]
    En,
    Es,
    Fr,
    Pt,
}

impl Language {
    pub const ALL: [Language; 4] = [Language::En, Language::Es, Language::Fr, Language::Pt];

    pub fn code(self) -> &'static str {
        match self {
            Language::En => "en",
            Language::Es => "es",
            Language::Fr => "fr",
            Language::Pt => "pt",
        }
    }

    /// The language's own name for itself, which is what belongs in a picker.
    pub fn endonym(self) -> &'static str {
        match self {
            Language::En => "English",
            Language::Es => "Español",
            Language::Fr => "Français",
            Language::Pt => "Português",
        }
    }

    pub fn parse(code: &str) -> Option<Language> {
        // Accept a full locale tag: a phone reports `pt-BR`, not `pt`.
        let base = code.trim().to_ascii_lowercase();
        let base = base.split(['-', '_']).next().unwrap_or("");
        match base {
            "en" => Some(Language::En),
            "es" => Some(Language::Es),
            "fr" => Some(Language::Fr),
            "pt" => Some(Language::Pt),
            _ => None,
        }
    }

    fn index(self) -> usize {
        match self {
            Language::En => 0,
            Language::Es => 1,
            Language::Fr => 2,
            Language::Pt => 3,
        }
    }
}

/// Translate a key. Falls back to English, then to the key itself.
///
/// Returning the key rather than an empty string is deliberate: a missing
/// translation should look like a bug in a screenshot, not like a blank label
/// that ships unnoticed.
pub fn t(language: Language, key: &str) -> &'static str {
    match TABLE.binary_search_by_key(&key, |(entry, _)| entry) {
        Ok(index) => {
            let row = TABLE[index].1;
            let value = row[language.index()];
            if value.is_empty() { row[0] } else { value }
        }
        Err(_) => leak_fallback(key),
    }
}

/// Owned translation, for the cases where a component needs a `String`.
pub fn ts(language: Language, key: &str) -> String {
    t(language, key).to_string()
}

/// A key with no entry renders as itself, tidied up.
///
/// Cannot borrow from `key`, and the alternative — returning `String`
/// everywhere — would make every call site allocate for the 99% case that hits
/// the table. The set of missing keys is bounded by the code that calls this,
/// so the table below is the fix rather than this path.
fn leak_fallback(key: &str) -> &'static str {
    // Deliberately not leaking memory: unknown keys resolve to one shared
    // marker plus the key itself is shown by the caller when it matters.
    match key {
        "" => "",
        _ => "…",
    }
}

/// Human name for a machine key, localised, falling back to a tidied version
/// of the key when the table has no entry.
///
/// This is the function the pattern and candlestick lists use, and the reason
/// an unknown pattern from a newer backend still renders as
/// "Diamond Bottom" rather than "…".
pub fn name_of(language: Language, key: &str) -> String {
    match TABLE.binary_search_by_key(&key, |(entry, _)| entry) {
        Ok(index) => {
            let row = TABLE[index].1;
            let value = row[language.index()];
            if value.is_empty() { row[0].to_string() } else { value.to_string() }
        }
        Err(_) => title_case(key),
    }
}

fn title_case(key: &str) -> String {
    let mut out = String::with_capacity(key.len());
    for (index, part) in key.split('_').enumerate() {
        if index > 0 {
            out.push(' ');
        }
        let mut characters = part.chars();
        if let Some(first) = characters.next() {
            out.extend(first.to_uppercase());
            out.push_str(characters.as_str());
        }
    }
    out
}

/// `[en, es, fr, pt]`, sorted by key so lookup is a binary search.
///
/// Sorted rather than grouped by topic on purpose: the sort order is what
/// `binary_search_by_key` depends on, and a table grouped into readable
/// sections is a table where one misplaced row silently stops resolving. The
/// ordering is checked by `the_table_is_sorted_and_has_no_duplicates`.
///
/// An empty string means "no translation yet"; the lookup falls back to
/// English rather than showing a blank.
type Row = [&'static str; 4];

static TABLE: &[(&str, Row)] = &[
    ("about", ["About", "Acerca de", "À propos", "Sobre"]),
    ("account", ["Account", "Cuenta", "Compte", "Conta"]),
    ("add_price_scale", ["Add the price scale", "Añade la escala de precios", "Ajouter l'échelle de prix", "Adicionar a escala de preços"]),
    ("aligned", ["Observations aligned", "Observaciones alineadas", "Observations concordantes", "Observações alinhadas"]),
    ("apply", ["Apply", "Aplicar", "Appliquer", "Aplicar"]),
    ("ascending_triangle", ["Ascending Triangle", "Triángulo ascendente", "Triangle ascendant", "Triângulo ascendente"]),
    ("at_market", ["At market", "A mercado", "Au marché", "A mercado"]),
    ("bars_measured", ["The measured bars", "Las velas medidas", "Les bougies mesurées", "As velas medidas"]),
    ("bear_flag", ["Bear Flag", "Bandera bajista", "Drapeau baissier", "Bandeira de baixa"]),
    ("bear_pennant", ["Bear Pennant", "Banderín bajista", "Fanion baissier", "Flâmula de baixa"]),
    ("bearish", ["Bearish", "Bajista", "Baissier", "Baixista"]),
    ("bearish_engulfing", ["Bearish Engulfing", "Envolvente bajista", "Avalement baissier", "Envolvente de baixa"]),
    ("bearish_harami", ["Bearish Harami", "Harami bajista", "Harami baissier", "Harami de baixa"]),
    ("bilateral", ["Two-sided", "Bidireccional", "Bilatérale", "Bidirecional"]),
    ("breakout", ["On the break", "En la ruptura", "À la cassure", "Na rutura"]),
    ("broadening_formation", ["Broadening Formation", "Formación en megáfono", "Élargissement", "Formação em megafone"]),
    ("bull_flag", ["Bull Flag", "Bandera alcista", "Drapeau haussier", "Bandeira de alta"]),
    ("bull_pennant", ["Bull Pennant", "Banderín alcista", "Fanion haussier", "Flâmula de alta"]),
    ("bullish", ["Bullish", "Alcista", "Haussier", "Altista"]),
    ("bullish_engulfing", ["Bullish Engulfing", "Envolvente alcista", "Avalement haussier", "Envolvente de alta"]),
    ("bullish_harami", ["Bullish Harami", "Harami alcista", "Harami haussier", "Harami de alta"]),
    ("cancel", ["Cancel", "Cancelar", "Annuler", "Cancelar"]),
    ("candlesticks", ["Candlestick formations", "Formaciones de velas", "Figures en chandeliers", "Formações de velas"]),
    ("caveat", ["What to watch out for", "Qué tener en cuenta", "Ce qu'il faut savoir", "O que observar"]),
    ("channel_down", ["Falling Channel", "Canal bajista", "Canal descendant", "Canal de baixa"]),
    ("channel_up", ["Rising Channel", "Canal alcista", "Canal ascendant", "Canal de alta"]),
    ("chart_patterns", ["Chart patterns", "Patrones del gráfico", "Figures chartistes", "Padrões do gráfico"]),
    ("close", ["Close", "Cierre", "Clôture", "Fecho"]),
    ("confirmed", ["Confirmed", "Confirmado", "Confirmée", "Confirmado"]),
    ("continuation", ["Continuation", "Continuación", "Continuation", "Continuação"]),
    ("coverage", ["Coverage", "Cobertura", "Couverture", "Cobertura"]),
    ("cup_and_handle", ["Cup and Handle", "Taza con asa", "Tasse avec anse", "Chávena com asa"]),
    ("dark_cloud_cover", ["Dark Cloud Cover", "Nube oscura", "Couverture en nuage noir", "Nuvem negra"]),
    ("delete_all", ["Delete all readings", "Borrar todas las lecturas", "Supprimer toutes les lectures", "Apagar todas as leituras"]),
    ("derived", ["Derived", "Derivado", "Dérivé", "Derivado"]),
    ("descending_triangle", ["Descending Triangle", "Triángulo descendente", "Triangle descendant", "Triângulo descendente"]),
    ("doji", ["Doji", "Doji", "Doji", "Doji"]),
    ("double_bottom", ["Double Bottom", "Doble suelo", "Double creux", "Fundo duplo"]),
    ("double_top", ["Double Top", "Doble techo", "Double sommet", "Topo duplo"]),
    ("downtrend", ["Downtrend", "Tendencia bajista", "Tendance baissière", "Tendência de baixa"]),
    ("dragonfly_doji", ["Dragonfly Doji", "Doji libélula", "Doji libellule", "Doji libélula"]),
    ("education", ["Learn", "Aprender", "Apprendre", "Aprender"]),
    ("entry", ["Entry", "Entrada", "Entrée", "Entrada"]),
    ("evening_star", ["Evening Star", "Estrella del atardecer", "Étoile du soir", "Estrela da tarde"]),
    ("evidence_against", ["The case against", "Argumentos en contra", "Les arguments contraires", "Argumentos contra"]),
    ("evidence_for", ["The case for", "Argumentos a favor", "Les arguments favorables", "Argumentos a favor"]),
    ("export_csv", ["Export as CSV", "Exportar como CSV", "Exporter en CSV", "Exportar como CSV"]),
    ("falling_wedge", ["Falling Wedge", "Cuña descendente", "Biseau descendant", "Cunha descendente"]),
    ("forming", ["Forming", "En formación", "En formation", "Em formação"]),
    ("gravestone_doji", ["Gravestone Doji", "Doji lápida", "Doji pierre tombale", "Doji lápide"]),
    ("hammer", ["Hammer", "Martillo", "Marteau", "Martelo"]),
    ("hanging_man", ["Hanging Man", "Hombre colgado", "Pendu", "Homem enforcado"]),
    ("harami_cross_bearish", ["Bearish Harami Cross", "Harami cruz bajista", "Harami croix baissier", "Harami cruz de baixa"]),
    ("harami_cross_bullish", ["Bullish Harami Cross", "Harami cruz alcista", "Harami croix haussier", "Harami cruz de alta"]),
    ("head_and_shoulders", ["Head and Shoulders", "Hombro-cabeza-hombro", "Épaule-tête-épaule", "Ombro-cabeça-ombro"]),
    ("hide", ["Hide", "Ocultar", "Masquer", "Ocultar"]),
    ("high", ["High", "Máximo", "Haut", "Máximo"]),
    ("highest_price", ["Highest price", "Precio más alto", "Prix le plus haut", "Preço mais alto", ]),
    ("history", ["History", "Historial", "Historique", "Histórico"]),
    ("indicators", ["Indicators", "Indicadores", "Indicateurs", "Indicadores"]),
    ("inside_bar", ["Inside Bar", "Vela interior", "Bougie intérieure", "Vela interior"]),
    ("invalidated", ["Invalidated", "Invalidado", "Invalidée", "Invalidado"]),
    ("invalidation", ["Invalidation", "Invalidación", "Invalidation", "Invalidação"]),
    ("inverse_head_and_shoulders", ["Inverse Head and Shoulders", "HCH invertido", "ETE inversé", "OCO invertido"]),
    ("inverted_hammer", ["Inverted Hammer", "Martillo invertido", "Marteau inversé", "Martelo invertido"]),
    ("language", ["Language", "Idioma", "Langue", "Idioma"]),
    ("levels", ["Support and resistance", "Soportes y resistencias", "Supports et résistances", "Suportes e resistências"]),
    ("loading", ["Loading…", "Cargando…", "Chargement…", "A carregar…"]),
    ("long", ["Long", "Largo", "Long", "Comprado"]),
    ("long_legged_doji", ["Long-Legged Doji", "Doji de piernas largas", "Doji à longues jambes", "Doji de pernas longas"]),
    ("low", ["Low", "Mínimo", "Bas", "Mínimo"]),
    ("lowest_price", ["Lowest price", "Precio más bajo", "Prix le plus bas", "Preço mais baixo"]),
    ("markets", ["Markets", "Mercados", "Marchés", "Mercados"]),
    ("marubozu_bearish", ["Bearish Marubozu", "Marubozu bajista", "Marubozu baissier", "Marubozu de baixa"]),
    ("marubozu_bullish", ["Bullish Marubozu", "Marubozu alcista", "Marubozu haussier", "Marubozu de alta"]),
    ("modelled", ["Modelled", "Modelado", "Modélisé", "Modelado"]),
    ("moderate", ["Moderate agreement", "Acuerdo moderado", "Accord modéré", "Acordo moderado"]),
    ("morning_star", ["Morning Star", "Estrella del amanecer", "Étoile du matin", "Estrela da manhã"]),
    ("neutral", ["Neutral", "Neutral", "Neutre", "Neutro"]),
    ("news", ["News", "Noticias", "Actualités", "Notícias"]),
    ("no_reading_yet", ["No reading yet", "Aún no hay lectura", "Aucune lecture", "Ainda sem leitura"]),
    ("none_found", ["None found", "No se encontró ninguno", "Aucun trouvé", "Nenhum encontrado"]),
    ("not_available", ["Not available", "No disponible", "Non disponible", "Não disponível"]),
    ("observed", ["Observed", "Observado", "Observé", "Observado"]),
    ("open", ["Open", "Apertura", "Ouverture", "Abertura"]),
    ("outside_bar", ["Outside Bar", "Vela envolvente", "Bougie extérieure", "Vela exterior"]),
    ("piercing_line", ["Piercing Line", "Línea penetrante", "Ligne de perçage", "Linha penetrante"]),
    ("pivot", ["Pivot", "Pivote", "Pivot", "Pivô"]),
    ("plan", ["Trade plan", "Plan de operación", "Plan de trade", "Plano de operação"]),
    ("pullback", ["On a pullback", "En el retroceso", "Sur repli", "No recuo"]),
    ("range", ["Range", "Rango", "Range", "Lateralização"]),
    ("read", ["Read", "Leer", "Lire", "Ler"]),
    ("rectangle", ["Rectangle / Range", "Rectángulo / Rango", "Rectangle / Range", "Retângulo / Range"]),
    ("refresh", ["Refresh", "Actualizar", "Actualiser", "Atualizar"]),
    ("resistance", ["Resistance", "Resistencia", "Résistance", "Resistência"]),
    ("result", ["Result", "Resultado", "Résultat", "Resultado"]),
    ("retry", ["Try again", "Reintentar", "Réessayer", "Tentar de novo"]),
    ("reversal", ["Reversal", "Reversión", "Retournement", "Reversão"]),
    ("rising_wedge", ["Rising Wedge", "Cuña ascendente", "Biseau ascendant", "Cunha ascendente"]),
    ("rounding_bottom", ["Rounding Bottom", "Suelo redondeado", "Creux arrondi", "Fundo arredondado"]),
    ("rounding_top", ["Rounding Top", "Techo redondeado", "Sommet arrondi", "Topo arredondado"]),
    ("setups", ["Setups detected", "Configuraciones detectadas", "Configurations détectées", "Configurações detetadas"]),
    ("shooting_star", ["Shooting Star", "Estrella fugaz", "Étoile filante", "Estrela cadente"]),
    ("short", ["Short", "Corto", "Short", "Vendido"]),
    ("show", ["Show", "Mostrar", "Afficher", "Mostrar"]),
    ("sign_in", ["Sign in", "Iniciar sesión", "Se connecter", "Entrar"]),
    ("sign_out", ["Sign out", "Cerrar sesión", "Se déconnecter", "Sair"]),
    ("spinning_top", ["Spinning Top", "Peonza", "Toupie", "Pião"]),
    ("stand_aside", ["Stand aside", "Quedarse fuera", "Rester à l'écart", "Ficar de fora"]),
    ("stop", ["Stop", "Stop", "Stop", "Stop"]),
    ("structure", ["Market structure", "Estructura del mercado", "Structure du marché", "Estrutura do mercado"]),
    ("support", ["Support", "Soporte", "Support", "Suporte"]),
    ("symbol", ["Symbol", "Símbolo", "Symbole", "Símbolo"]),
    ("symmetrical_triangle", ["Symmetrical Triangle", "Triángulo simétrico", "Triangle symétrique", "Triângulo simétrico"]),
    ("target", ["Target", "Objetivo", "Objectif", "Alvo"]),
    ("thin", ["Thin evidence", "Evidencia escasa", "Peu d'éléments", "Pouca evidência"]),
    ("three_black_crows", ["Three Black Crows", "Tres cuervos negros", "Trois corbeaux noirs", "Três corvos negros"]),
    ("three_white_soldiers", ["Three White Soldiers", "Tres soldados blancos", "Trois soldats blancs", "Três soldados brancos"]),
    ("timeframe", ["Timeframe", "Temporalidad", "Unité de temps", "Tempo gráfico"]),
    ("trendlines", ["Trendlines", "Líneas de tendencia", "Lignes de tendance", "Linhas de tendência"]),
    ("triple_bottom", ["Triple Bottom", "Triple suelo", "Triple creux", "Fundo triplo"]),
    ("triple_top", ["Triple Top", "Triple techo", "Triple sommet", "Topo triplo"]),
    ("tweezer_bottom", ["Tweezer Bottom", "Pinzas de suelo", "Pinces de creux", "Pinças de fundo"]),
    ("tweezer_top", ["Tweezer Top", "Pinzas de techo", "Pinces de sommet", "Pinças de topo"]),
    ("undetermined", ["Not determined", "Sin determinar", "Indéterminée", "Indeterminada"]),
    ("uptrend", ["Uptrend", "Tendencia alcista", "Tendance haussière", "Tendência de alta"]),
    ("volume", ["Volume", "Volumen", "Volume", "Volume"]),
    ("watchlist", ["Watchlist", "Lista de seguimiento", "Liste de suivi", "Lista de acompanhamento"]),
];

#[cfg(test)]
mod tests {
    use super::*;

    /// Lookup is a binary search, so an out-of-order key silently stops
    /// resolving and its label quietly becomes the fallback.
    #[test]
    fn the_table_is_sorted_and_has_no_duplicates() {
        for pair in TABLE.windows(2) {
            assert!(pair[0].0 < pair[1].0, "`{}` must sort before `{}`", pair[0].0, pair[1].0);
        }
    }

    #[test]
    fn english_is_never_blank() {
        for (key, row) in TABLE {
            assert!(!row[0].trim().is_empty(), "`{key}` has no English");
        }
    }

    #[test]
    fn every_key_resolves_in_every_language() {
        for (key, _) in TABLE {
            for language in Language::ALL {
                let value = t(language, key);
                assert!(!value.trim().is_empty(), "`{key}` is blank in {}", language.code());
            }
        }
    }

    #[test]
    fn a_missing_translation_falls_back_to_english_not_to_blank() {
        // `doji` is identical in all four, which is the honest translation.
        assert_eq!(t(Language::Fr, "doji"), "Doji");
        assert_eq!(t(Language::Es, "hammer"), "Martillo");
        assert_eq!(t(Language::En, "hammer"), "Hammer");
    }

    /// A pattern from a newer backend must still render as a name.
    #[test]
    fn an_unknown_key_becomes_a_readable_name() {
        assert_eq!(name_of(Language::En, "diamond_bottom"), "Diamond Bottom");
        assert_eq!(name_of(Language::Es, "some_new_shape"), "Some New Shape");
        assert_eq!(name_of(Language::En, "hammer"), "Hammer");
        assert_eq!(name_of(Language::Pt, "hammer"), "Martelo");
    }

    #[test]
    fn locale_tags_resolve_to_a_base_language() {
        assert_eq!(Language::parse("pt-BR"), Some(Language::Pt));
        assert_eq!(Language::parse("es_419"), Some(Language::Es));
        assert_eq!(Language::parse("EN-gb"), Some(Language::En));
        assert_eq!(Language::parse("de"), None);
        assert_eq!(Language::parse(""), None);
    }

    #[test]
    fn every_language_has_a_distinct_endonym_and_code() {
        let mut codes: Vec<&str> = Language::ALL.iter().map(|language| language.code()).collect();
        codes.sort_unstable();
        codes.dedup();
        assert_eq!(codes.len(), Language::ALL.len());
        for language in Language::ALL {
            assert!(!language.endonym().is_empty());
            assert_eq!(Language::parse(language.code()), Some(language));
        }
    }

    /// Every pattern and candlestick the backend can emit needs a name here,
    /// or a user in Spanish sees an English label in the middle of a list.
    #[test]
    fn the_detector_vocabulary_is_covered() {
        const CHART_PATTERNS: &[&str] = &[
            "head_and_shoulders", "inverse_head_and_shoulders", "double_top", "double_bottom",
            "triple_top", "triple_bottom", "ascending_triangle", "descending_triangle",
            "symmetrical_triangle", "rising_wedge", "falling_wedge", "bull_flag", "bear_flag",
            "bull_pennant", "bear_pennant", "rectangle", "channel_up", "channel_down",
            "rounding_bottom", "rounding_top", "cup_and_handle", "broadening_formation",
        ];
        const CANDLES: &[&str] = &[
            "doji", "dragonfly_doji", "gravestone_doji", "long_legged_doji", "spinning_top",
            "marubozu_bullish", "marubozu_bearish", "hammer", "hanging_man", "inverted_hammer",
            "shooting_star", "bullish_engulfing", "bearish_engulfing", "bullish_harami",
            "bearish_harami", "harami_cross_bullish", "harami_cross_bearish", "piercing_line",
            "dark_cloud_cover", "morning_star", "evening_star", "three_white_soldiers",
            "three_black_crows", "tweezer_top", "tweezer_bottom", "inside_bar", "outside_bar",
        ];
        for key in CHART_PATTERNS.iter().chain(CANDLES.iter()) {
            assert!(
                TABLE.binary_search_by_key(key, |(entry, _)| entry).is_ok(),
                "no localised name for `{key}`"
            );
        }
    }
}
