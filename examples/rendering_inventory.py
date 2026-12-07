"""Capability-to-gallery coverage; each named visual API has a runnable example."""
# (capability, native APIs, gallery slugs). Services without distinct visuals are
# grouped with the rendering types they support; this is not a performance claim.
CAPABILITIES = (
 ('Cartesian geometry and combinations',('Chart','Series','ChartKind','BarMode'),('bar','line','area','scatter','bar-stacked','bar-share','area-stacked','area-share','mixed','bubble')),
 ('Numeric samples, null gaps, dates, log and reversed axes',('Axis','Scale'),('numeric-gaps','date-log-reversed','spectrum')),
 ('Data-coordinate callouts',('Annotation',),('data-callouts',)),
 ('Single-total and per-dataset radial charts',('PieChart','DoughnutChart','RingChart'),('pie','doughnut','rings','rings-zero-cutout')),
 ('Common-denominator category shares',('CategoryShareRings',),('category-rings-benthic',)),
 ('Signal, spectrum, histogram density and levels',('waveform','spectrum','density','LevelMeter'),('waveform','spectrum','density','meter')),
 ('Matrices and shared-axis charts',('Heatmap','ColorScale','PanelChart'),('heatmap','panels')),
 ('Explicit bins, sample locations, missing masks and supplied shares',('ScientificPanels','ScientificPanel','PanelSeries','PanelScale','PanelMarker'),('scientific-explicit-panels',)),
 ('Gaussian density and highlighted circles',('GaussianScatter','gaussian_grid'),('gaussian-density','gaussian-circles','gaussian-both')),
 ('Directed ports and all schematic symbols',('DirectedGraph','GraphNode','GraphPort','GraphEdge','SchematicSymbols'),('directed','schematic','symbols')),
 ('Decorative graph node bodies',('NodeShape','BombNodeShape'),('directed','decorative-nodes')),
 ('Class, injection, signal and flow diagrams',('TypedDiagram','DiagramNode','DiagramEdge'),('typed-class','typed-injection','typed-signal','typed-flow','typed-implementation','typed-dependency','typed-association','typed-composition')),
 ('Diagram groups and paired/radial boundaries',('DiagramGroup','DiagramRegion'),('typed-flow','typed-regions-paired','typed-regions-radial')),
 ('Routed connections and cable/fuse treatments',('ConnectionStyle','ConnectionSkin','FuseConnectionSkin','QuarterInchCableSkin'),('line-electrical','connection-arrows','connection-fuse','connection-cable')),
 ('Literal source, tokens, wrapping, emphasis and columns',('CodeFigure','TokenSpan','syntax_spans'),('code-literal','code-columns','code-markdown','code-yaml','code-benthic')),
 ('Digital clocks, signed decimals and units',('SevenSegmentDisplay',),('digital-display-neutral','digital-display-aqua','numeric-readouts')),
 ('Pointer and caret geometry',('ScreenPointer','ScreenCaret'),('screen-indicators-neutral','screen-indicators-aqua','resolved-mobile-snapshots')),
 ('Positioned static desktops and window chrome',('Desktop','PlacedWindow','Window'),('desktop-neutral','desktop-aqua','window')),
 ('Scrolled monospaced terminal output',('TerminalView',),('terminal-scroll','desktop-neutral')),
 ('Resolved screen snapshots',('ResolvedSceneService','RenderSession'),('resolved-mobile-snapshots',)),
 ('Weighted, measured and grid composition',('Figure','ChartView','Grid','Row','Column','MeasuredColumn','Sized'),('grid','widgets-rich-text','image-fit')),
 ('Buttons, wrapped paragraphs and styled text spans',('Button','TextBlock','RichText','Span'),('widgets-rich-text',)),
 ('Embedded PNG fit policies',('ImageView','SceneImage'),('image-fit',)),
 ('Authored cubic/quadratic vector paths',('Path','PathView'),('vector-paths',)),
 ('Scene primitives, typography, clipping and transparency',('Scene','Rectangle','Circle','Polyline','Group','Text','TextLayout','FontProvider'),('scene-typography','vector-paths','resolved-mobile-snapshots')),
 ('Measured captions, keys and compact canvases',('AnnotatedFigure','FigureAnnotation','FigureComposer','CompositionOptions'),('annotated-figure','compact-composer','scientific-explicit-panels')),
 ('Coordinated skins and palettes',('WidgetSkin','AquaSkin','Skin','PaletteSkin'),('skin-neutral','skin-aqua','skin-benthic','skin-skittles','skin-watercolor','skin-dusk')),
 ('SVG Skin Pack chrome artifacts',('SkinPackConfig','bake_svg_skin_pack','validate_skin_pack','load_skin_pack','SkinPack'),('skin-pack-chrome','window','skin-neutral','skin-aqua')),
)

CAPABILITIES += (
 ('Compact supplied observations',('CompactWaveform','CompactSpectrum','CompactMeter'),tuple(kind+'-'+skin for kind in ('compact-waveform','compact-spectrum','compact-meter') for skin in ('neutral','aqua','benthic','skittles','watercolor','dusk'))),
 ('Fitting, signed scales and dense labels',('Text','ColorScale','Axis'),('fitted-text','signed-scale-neutral','dense-labels-neutral')),
 ('Measured graph policies and symbol metadata',('GraphOptions','GraphPlan','SymbolMetadata'),('graph-lr','graph-rl','graph-tb','graph-bt','graph-feedback','graph-network','grouped-regions','studio-routing')),
)

CAPABILITIES += (("Paired dotted boundaries and regional deployment",("TypedDiagram","DiagramRegion","DiagramGroup"),("dotted-regions-horizontal","dotted-regions-vertical",*("regional-deployment-"+skin for skin in ("neutral","aqua","benthic","skittles","watercolor","dusk")))),)

CAPABILITIES += (('External desktop and instruments', ('SkinSymbol','SkinPanel','SkinControl','NumericWidget'), ('external-studio-digital','external-studio-analogue')), )
