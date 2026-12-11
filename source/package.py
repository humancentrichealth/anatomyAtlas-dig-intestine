# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Compile and verify the full-extent bowel native release candidate."""
from html import escape
import json
import os
from pathlib import Path
import struct
import subprocess
import sys

import author as a

n=a.native
n.HERE=a.HERE
n.SLUG=a.SLUG
n.ASSET=a.ASSET
n.PRODUCER=a.PRODUCER
C=a.HERE/'canonical'
E=C/'export'
BUNDLE=C/(a.SLUG+'.hmc')
PB=E/(a.SLUG+'.10d')
ONTOLOGY=Path('C:/github/ontology/biomedical/uberon/uberon.q42')
UB='http://purl.obolibrary.org/obo/UBERON_'
PFX='@prefix a: <urn:qualia:anatomy:atlas:> .\n@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'

def save(path,value):n.save(C/path,value)
def write(path,value):(C/path).write_text(value,encoding='utf-8')


def semantics(sections):
    C.mkdir(exist_ok=True)
    ids={'duodenum-d1':('0002114','duodenum'),'duodenum-d2':('0002114','duodenum'),
       'duodenum-d3':('0002114','duodenum'),'duodenum-d4':('0002114','duodenum'),
       'jejunum':('0002115','jejunum'),'ileum':('0002116','ileum'),'ileocecal-valve':('0000569','ileocecal valve'),
       'vermiform-appendix':('0001154','vermiform appendix'),'ascending-colon':('0001156','ascending colon'),
       'transverse-colon':('0001157','transverse colon'),'descending-colon':('0001158','descending colon'),
       'sigmoid-colon':('0001159','sigmoid colon'),'rectal-ampulla':('0001052','rectum'),
       'anal-canal':('0000159','anal canal'),'anal-verge':('0001245','anus')}
    references={}
    for code,label in set(ids.values()):
        iri=UB+code
        rows=n.sparql(ONTOLOGY,f'SELECT ?label WHERE {{ <{iri}> <http://www.w3.org/2000/01/rdf-schema#label> ?label }}',C/(code+'-label.log'),16)
        assert any(x['?label'].split('@')[0].strip('"').casefold()==label for x in rows),(code,label,rows)
        references[iri]={'label':label,'rows':rows}
    save('ontology-readback.json',dict(vault=a.pin(ONTOLOGY),references=references))
    statements=[a.NOTICE,PFX,f'<{a.ASSET}> a a:ContinuousIntestinalTeachingTract ; rdfs:label "Complete adult small and large intestinal tract" .']
    for name in a.PARTS:
        iri=a.ASSET+'#'+name
        statements.append(f'<{a.ASSET}> a:hasPart <{iri}> .\n<{iri}> a a:IntestinalAnatomicalPart ; rdfs:label {json.dumps(name.replace("-"," "))} .')
        if name in ids:statements.append(f'<{iri}> a:anatomicalReference <{UB}{ids[name][0]}> .')
    for scope,iri in a.CAVITIES.items():
        statements.append(f'<{a.ASSET}> a:hasLumen <{iri}> .\n<{iri}> a a:FluidLumenRegion ; rdfs:label {json.dumps(iri.split("#")[1].replace("-"," "))} .')
    primary_chain=['duodenum-d1','duodenum-d2','duodenum-d3','duodenum-d4','duodenojejunal-flexure','jejunum','ileum','ileocecal-valve',
       'cecum','ascending-colon','hepatic-flexure','transverse-colon','splenic-flexure','descending-colon','sigmoid-colon',
       'rectosigmoid-junction','rectal-ampulla','anorectal-junction','anal-canal','anal-verge']
    for x,y in zip(primary_chain,primary_chain[1:]):statements.append(f'<{a.ASSET}#{x}> a:aboralContinuation <{a.ASSET}#{y}> .')
    statements.extend([f'<{a.ASSET}#cecum> a:blindSideBranch <{a.ASSET}#vermiform-appendix> .',
        f'<{a.CAVITIES["small"]}> a:communicatesWith <{a.CAVITIES["large"]}> ; a:communicatesThrough <{a.ASSET}#ileocecal-valve> .',
        f'<{a.CAVITIES["large"]}> a:communicatesWith <{a.CAVITIES["anorectal"]}> ; a:communicatesThrough <{a.ASSET}#rectosigmoid-junction> .',
        f'<{a.CAVITIES["small"]}> a:anatomicallyOpenAt <{a.ASSET}#pyloric-connection> .',
        f'<{a.CAVITIES["anorectal"]}> a:anatomicallyOpenAt <{a.ASSET}#anal-verge> .'])
    for item in sections.values():
        iri=a.ASSET+'#'+item['selectedName']
        statements.extend([f'<{a.ASSET}> a:hasSection <{iri}> .',f'<{iri}> a:sectionOf <{item["targetIri"]}> .'])
    for title,url in a.REFERENCES.items():
        statements.append(f'<{a.ASSET}> a:evidence <{url}> .\n<{url}> rdfs:label {json.dumps(title)} .')
    old='urn:qualia:anatomy:medical-atlas:digestive:adult-reference:adult-ileocecal-valve-cecum-and-vermiform-appendix-junction:r2'
    statements.append(f'<{a.ASSET}> a:verifiedRegionalDetail <{old}> .')
    graph='\n'.join(statements)+'\n'
    write('element.n3',graph)
    write(a.SLUG+'.n3',graph+f'<{a.ASSET}> a:scope {json.dumps(a.SCOPE)} ; a:openScope {json.dumps(a.OPEN_SCOPE)} .\n')
    write('element.shacl.ttl',a.NOTICE+'\n'+PFX+'@prefix sh: <http://www.w3.org/ns/shacl#> .\n'+
        'a:FluidLumenShape a sh:NodeShape ; sh:targetClass a:FluidLumenRegion ; sh:nodeKind sh:IRI .\n')
    write('element.shex',a.NOTICE+'\nPREFIX a: <urn:qualia:anatomy:atlas:>\n<FullTract> { a:hasPart IRI + ; a:hasLumen IRI {3} }\n')
    write('partonomy-rules.n3',a.NOTICE+'\n'+PFX+'{ ?x a:hasLumen ?y . ?y a:communicatesWith ?z . } => { ?x a:connectedRegion ?z . } .\n')
    write('authorship.n3',a.NOTICE+'\n'+PFX+f'<{a.ASSET}> a:creator "Timothy Charles Holborn" ; a:license <https://creativecommons.org/licenses/by-nc-nd/4.0/> .\n')
    write('manifest.q42.yaml',a.NOTICE+f'''\nschema: yaml-ld-q42\nversion: 2\nentity_iri: "{a.ASSET}"
strata:
  L0: Native continuous intestinal wall and explicit open tissue boundaries
  L1: Registered sphincter and motility morph references with SKL1/SKL2
  L2: Morphological teaching challenge, tissue/fluid solver unmodeled
  L3: Unmodeled
  L4: Adult gross anatomy
  L5: Unmodeled
  L6: L6QuantumPhysics
  L6QuantumPhysics: Unmodeled
''')
    write('species.md',a.NOTICE+'\n# Complete adult intestinal tract\n\n'+a.SCOPE+'\n\n'+a.OPEN_SCOPE+
        '\n\n## References\n\n'+''.join(f'- [{k}]({url})\n' for k,url in a.REFERENCES.items()))
    parity={}
    for stem in ('element',a.SLUG):
        vault=C/(stem+'.q42')
        if not vault.exists():n.native(['compile','--source',C/(stem+'.n3'),'--out',vault,'--format','n3'],C/(stem+'-compile.log'))
        observed={}
        for key,expected in [('hasPart',{a.ASSET+'#'+k for k in a.PARTS}),('hasLumen',set(a.CAVITIES.values())),
                           ('hasSection',{a.ASSET+'#'+item['selectedName'] for item in sections.values()})]:
            q=f'SELECT ?id WHERE {{ <{a.ASSET}> <urn:qualia:anatomy:atlas:{key}> ?id }}'
            rows=n.sparql(vault,q,C/(stem+'-'+key+'.log'),100)
            got={x['?id'].strip('<>') for x in rows}
            assert got==expected,(stem,key,got^expected)
            observed[key]=sorted(got)
        parity[stem]=dict(vault=a.pin(vault),observed=observed)
    save('semantic-parity.json',parity)


def anatomy_plate():
    main,app,cecal=a.paths_from_shape()
    paths=[(main,'#8d5035'),(app,'#156c61'),(cecal,'#156c61')]
    markup=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 850" width="1100" height="850">',
       '<rect width="1100" height="850" fill="#fbf6ed"/>',
       '<g fill="#2a2520" font-family="Arial,sans-serif">',
       '<text x="28" y="41" font-size="27">Verified intestinal lumen paths</text>']
    for i,(h,v,title) in enumerate([(0,1,'Anterior projection'),(2,1,'Sagittal projection')]):
        x0=32+i*548;y0=100
        pts=[p for fields,_ in paths for _,p in fields]
        mn=[min(p[j] for p in pts) for j in (h,v)];mx=[max(p[j] for p in pts) for j in (h,v)]
        scale=min(460/(mx[0]-mn[0]),650/(mx[1]-mn[1]))
        def proj(point):return x0+(point[h]-mn[0])*scale,y0+(mx[1]-point[v])*scale
        markup.append(f'<text x="{x0}" y="74" font-size="15">{title}</text>')
        for state,color in paths:
            cur=' '.join(f'{x:.2f},{y:.2f}' for x,y in (proj(p) for _,p in state))
            markup.append(f'<polyline points="{cur}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
        for names,title in [('duodenojejunal-flexure','Duodenojejunal flexure'),('hepatic-flexure','Hepatic flexure'),
           ('splenic-flexure','Splenic flexure'),('ileocecal-valve','Ileocecal valve'),('rectal-ampulla','Rectal ampulla'),('anal-verge','Anal verge')]:
            p=next(p for name,p in main if name==names)
            x,y=proj(p)
            if i==0 or names in ('duodenojejunal-flexure','ileocecal-valve','anal-verge'):
                markup.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="#252f47"/><text x="{x+7:.2f}" y="{y-4:.2f}" font-size="11">{escape(title)}</text>')
        x,y=proj(app[-1][1]);markup.append(f'<text x="{x+8:.2f}" y="{y:.2f}" font-size="11">Blind appendix</text>')
    markup.extend(['<text x="28" y="816" font-size="14">Native anatomical station centers, with exact segment–wall intersection verification</text>','</g>','</svg>'])
    write('intestinal-path-projections.svg','\n'.join(markup)+'\n')


def section_plate(sections):
    primary=a.surface.mesh_surface(a.canonical_source('whole'))
    actual={'small':'Descending duodenum, exact axial','large':'Ascending colon, 72° oblique',
            'anorectal':'Rectal ampulla, 76° oblique'}
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1230" height="760" viewBox="0 0 1230 760">',
         '<rect width="1230" height="760" fill="#fbf6ed"/>',
         '<g fill="#2a2520" font-family="Arial,sans-serif">',
         '<text x="32" y="46" font-size="27">Intestinal wall and lumen sections</text>']
    for i,(kind,item) in enumerate(sections.items()):
        x=32+i*399
        nominal=a.surface.cut_contours(primary,item['nominalPlaneAbcd'])['loops']
        cut=a.surface.cut_contours(a.surface.mesh_surface(a.section_source(kind)),item['planeAbcd'])['loops']
        for pts,top,local in ((nominal,82,False),(cut,414,True)):
            xy=[p for r in pts for p in r['sectionCoordinates']]
            lx,ly,rx,ry=min(q[0] for q in xy),min(q[1] for q in xy),max(q[0] for q in xy),max(q[1] for q in xy)
            scale=min(356/(rx-lx),244/(ry-ly))
            def trace(obj):
                return 'M'+' L'.join(f'{x+9+(p-lx)*scale:.3f},{top+277-(q-ly)*scale:.3f}' for p,q in obj['sectionCoordinates'])+' Z'
            svg.append(f'<path fill="#d7a88b" stroke="#683c2a" stroke-width="1" fill-rule="evenodd" d="{" ".join(map(trace,pts))}"/>')
            if local:
                for raw in pts:
                    if raw['nestingDepth']%2:svg.append(f'<path fill="#50768c" stroke="#274557" stroke-width="1.1" d="{trace(raw)}"/>')
        control=item['nominalName'].replace('-',' ').capitalize()
        svg.append(f'<text x="{x}" y="79" font-size="15">{escape(control)}</text>')
        svg.append(f'<text x="{x}" y="402" font-size="17">{escape(actual[kind])}</text>')
        svg.append(f'<text x="{x}" y="727" font-size="15">{item["genuineLumenTriangles"]:,} native lumen triangles</text>')
    svg.extend(['</g>','</svg>'])
    write('intestinal-native-sections.svg','\n'.join(svg)+'\n')


def validate_model():
    points,_=n.decode_geometry(PB)
    span=max(p[1] for p in points)-min(p[1] for p in points)
    fields=[dict(name=k,value=v,claim_basis=b) for k,v,b in [
       ('height_or_length_m',span,'Derived'),('body_mass_kg',None,'Unknown'),('cortical_bmd_g_cm3',None,'Unknown'),
       ('kinematic_solver_regime','Registered SKL2 and sampled native contractile shape motion','ModelAssumption'),
       ('joint_swing_twist_limits',[0,0,0,0],'ModelAssumption'),('musculotendon_actuation_pathways',None,'Unknown'),
       ('multiscale_strata_l0_l6',['L0','L1','L2','L3','L4','L5','L6QuantumPhysics'],'Derived')]]
    args=dict(subject_class='HumanAnatomy',asset_10d_path=str(PB),fields=fields,data_ttl=(C/'element.n3').read_text(encoding='utf-8'),
        shapes_ttl=(C/'element.shacl.ttl').read_text(encoding='utf-8'))
    messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-03-26','capabilities':{},
        'clientInfo':{'name':a.PRODUCER,'version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},
        {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'synth_validate_model','arguments':args}}]
    result=subprocess.run([str(n.SYNTH),'mcp'],cwd=a.HERE,env=dict(os.environ,SYNTH_INPUT_ROOT='C:/github',SYNTH_OUTPUT_ROOT=str(a.HERE)),
        input='\n'.join(map(json.dumps,messages))+'\n',capture_output=True,encoding='utf-8',timeout=180,check=True)
    d=next(json.loads(line)['result'] for line in result.stdout.splitlines() if json.loads(line).get('id')==2)
    report=d.get('structuredContent') or json.loads(d['content'][0]['text'])
    assert report['status']=='pass' and report['shacl_extension_validation']['conforms'],report
    save('model-validation.json',dict(fields=fields,result=report))


def verify():
    metrics=n.inspect_leaf(PB)
    assert metrics['meshTriangles']>=6000 and len(metrics['shells'])==1
    assert all(metrics[k] for k in ('hasSkl2','hasHolo','hasSdfb','hasCbld'))
    assert not any(metrics[k] for k in ('boundaryEdges','nonmanifoldEdges','unbalancedEdges','degenerateFaces'))
    assert n.decode_geometry(PB)==n.decode_geometry(a.canonical_source('whole'))
    payload=a.binary_sections(PB)
    assert payload[24]==(E/(a.SLUG+'.sdfb')).read_bytes()
    sk=payload[16]; magic,version,_,count=struct.unpack_from('<4sHHH',sk)
    assert (magic,version,count)==(b'SKL2',2,len(a.rig_rows()))
    addresses={}
    for iri,parent in a.rig_rows():
        h=0xcbf29ce484222325
        for byte in iri.encode():h=((h^byte)*0x100000001b3)&0xffffffffffffffff
        digest=(h&0x0fffffffffffffff).to_bytes(8,'little')
        at=sk.index(digest,32)
        assert sk.find(digest,at+8)==-1 and iri.encode() in payload[8]
        assert struct.unpack_from('<H',sk,at+8)[0]==parent
        addresses[iri]=dict(parent=parent,nativeJointOffset=at,fingerprint=digest[::-1].hex())
    strict=n.reopen_overlay(C)
    n.preview_overlay(C)
    technical=n.verify_overlay(C)
    parity=n.verify_hmc_members(BUNDLE,E,[a.SLUG+'.10d',a.SLUG+'.sdfb','element.q42',a.SLUG+'.q42'])
    validate_model()
    save('native-verification.json',dict(nativeLeaf=metrics,strict=a.pin(strict),bundle=a.pin(BUNDLE),allSkl2Rows=addresses,
          exactPrimaryMeshParity=True,technical=technical,memberParity=parity))


def bundle():
    C.mkdir(exist_ok=True)
    sections=a.selected_sections()
    save('native-section-matrix.json',dict(sections=sections))
    semantics(sections)
    anatomy_plate()
    section_plate(sections)
    run=a.run_path()
    members={}
    def add(key,kind,path):
        assert path.is_file(),path
        members[key]=(f'input-{len(members)}',kind,path)
    for extension in ('10d','sdfb'):
        p=a.field_folder('whole')/(a.SLUG+'.'+extension)
        add(p.name,extension,p)
    for scope in ('whole','small','large','anorectal'):
        p=a.section_source(scope);add('registered/'+p.name,'10d',p)
        if scope!='whole':
            add('registered/'+scope+'.sdfb','sdfb',p.parent/(scope+'.sdfb'))
            add('verification/'+scope+'-registered-cuff.json','json',run/scope/'registered-section-profile.json')
        add('authoring/'+scope+'.vibe','vibe',p.parent.parent/'source.vibe')
    for directory in ('sections','diagnostics'):
        for p in sorted((run/'native-sections/export'/directory).glob('*.json')):add(directory+'/'+p.name,'json',p)
    add('authoring/native-sections.vibe','vibe',run/'native-sections/source.vibe')
    for file in ('shape.json','physical-topology.json','physical-continuity.json','signed-14-edge-continuity.json','landmark-motion-measurements.json'):
        add('verification/'+file,'json',run/'whole'/file)
    for potential in ('regional-signed-14-edge.json','native-field-alias-diagnostic.json','valve-regional-signature.json'):
        p=run/'whole'/potential
        if p.exists():add('verification/'+potential,'json',p)
    for ext in ('10d','sdfb'):
        ap=a.section_source('appendix') if ext=='10d' else a.field_folder('appendix')/'appendix.sdfb'
        add('registered/'+ap.name,ext,ap)
    add('authoring/appendix.vibe','vibe',a.field_folder('appendix').parent/'source.vibe')
    add('verification/appendix-registered-signed.json','json',run/'whole/appendix-registered-signed.json')
    add('verification/appendix-mesh-registration.json','json',run/'appendix/crop-registration.json')
    add('motion/full-bowel-contraction-rig.10d','10d',run/'motion/export/full-bowel-contraction-rig.10d')
    add('motion/actuated-anatomical-wall.10d','10d',a.canonical_source('actuated'))
    add('verification/motion-replay.json','json',run/'motion/motion-replay.json')
    add('authoring/contraction.vibe','vibe',run/'motion/source.vibe')
    for scope,p in a.SOURCES.items():add('historical/'+scope+'.10d.source','binary',p)
    add('verification/independent-cap-centroids.py','text',a.HERE/'supervisor/independent-cap-centroids.py')
    for name in ('shape.cjs','author.py','package.py'):add('authoring/'+name,'text',a.HERE/name)
    for filename,kind in [('element.n3','n3'),(a.SLUG+'.n3','n3'),('element.shacl.ttl','ttl'),('element.shex','text'),
       ('partonomy-rules.n3','n3'),('authorship.n3','n3'),('manifest.q42.yaml','yaml'),('species.md','text'),
       ('semantic-parity.json','json'),('ontology-readback.json','json'),('native-section-matrix.json','json'),
       ('element.q42','q42'),(a.SLUG+'.q42','q42'),('intestinal-path-projections.svg','svg'),('intestinal-native-sections.svg','svg')]:add(filename,kind,C/filename)
    expr=','.join(f'{{key:"{target}",input:"{token}",kind:"{kind}"}}' for target,(token,kind,path) in members.items())
    n.execute_vibe(C,a.NOTICE.replace('# ','// ')+f'let mut asset = {{files:[{expr}]}};\n',BUNDLE.name,members.values())
    verify()


def handoff():
    sections=json.loads((C/'native-section-matrix.json').read_bytes())['sections']
    tests=json.loads((C/'native-verification.json').read_bytes())
    files=dict(leaf=PB,field=E/(a.SLUG+'.sdfb'),bundle=BUNDLE,elementVault=E/'element.q42',structureVault=E/(a.SLUG+'.q42'))
    preview={k:a.pin(C/'preview'/f'{v}-view-assumed.png') for k,v in [('front','front'),('side','side'),('threeQuarter','three-quarter')]}
    strict=C/'strict'/BUNDLE.name
    assert n.sha(BUNDLE)==n.sha(strict)
    physical=json.loads((E/'verification/physical-continuity.json').read_bytes())
    sampled=json.loads((E/'verification/signed-14-edge-continuity.json').read_bytes())
    limits=dict(chartOrientation=physical['coordinateConvention'],chartLengthsM=physical['articulatedChartLengthM'],
        lengthApplicability=physical['lengthApplicability'],genuinelyOpenNativeTermini=sampled['openTermini'],
        coarseResolvedAnatomy='Main continuous small/large/anorectal path: all exact wall-vetted registered junction witnesses.',
        appendixContinuityEvidence=a.pin(E/'verification/appendix-registered-signed.json'),
        unresolvedCoarseSampledIntervals=sampled['unresolvedSampledIntervals'])
    alias=E/'verification/native-field-alias-diagnostic.json'
    if alias.exists():
        data=json.loads(alias.read_bytes())
        limits.update(rawWhole56ExteriorShortcutAfterMasking=bool(data['rawExteriorReach']),
            wallVettedExteriorReachAfterMasking=bool(data['wallVettedExteriorReach']),
            directedRawShortcutExamples=data['frontierAliasCount'],wholeRaw56StandaloneTransport=False,
            aliasEvidence=a.pin(alias))
    proof=[C/'native-verification.json',C/'model-validation.json',C/'native-section-matrix.json',C/'preview/review-receipt.json',
           *(E/'verification'/p for p in ['physical-continuity.json','physical-topology.json','signed-14-edge-continuity.json',
             'motion-replay.json','landmark-motion-measurements.json','appendix-registered-signed.json']),(E/'intestinal-path-projections.svg'),(E/'intestinal-native-sections.svg')]
    proof.extend(p for p in (E/'verification').glob('*.json') if p.name.startswith(('regional-','native-field-alias','valve-')))
    selection=a.HERE/'selection.json'
    n.save(selection,dict(job=a.JOB,assetId=a.ASSET,producer=a.PRODUCER,scope=a.SCOPE,openScope=a.OPEN_SCOPE,mode='repaired',
        packageRoot=a.HERE.as_posix(),files={k:a.pin(v) for k,v in files.items()},threeViews=preview,strictHmc=a.pin(strict),
        reviewEvidence=[a.pin(p) for p in proof],transportLimit=limits))
    claims={selection,a.HERE/'author.py',a.HERE/'package.py',a.HERE/'shape.cjs',strict,*files.values(),*proof,
        *(Path(k['path']) for k in preview.values())}
    claims.update(p for p in C.rglob('*') if p.is_file() and 'strict' not in p.relative_to(C).parts and p.suffix!='.lock')
    target={}
    planes={}
    for scope,item in sections.items():
        iri=item['targetIri']
        target[iri]=dict(member=item['member'],sourceSha256=item['source']['sha256'],mode='enclosed',
            genuineLumenTriangles=item['genuineLumenTriangles'],rawNativeLumenTriangles=item['rawNativeLumenTriangles'],
            excludedBoundaryTriangles=item['excludedBoundaryTriangles'],offTargetComponents=item['offTargetComponents'],
            boundaryComparison=item['boundaryComparison'],
            sourceBoundContour=item['actualLocalContour'],artifacts=[a.pin(E/'verification'/(scope+'-registered-cuff.json')),
            a.pin(C/'native-section-matrix.json'),a.pin(E/'verification/physical-continuity.json'),
            a.pin(E/'verification/independent-cap-centroids.py')])
        planes[item['nominalName']]=dict(member=item['nominalMember'],reason='Exact cardinal morphology control on the neutral whole source. The independently sectioned named lumen uses the registered source and corresponding measured plane.',
            planeAbcd=item['nominalPlaneAbcd'])
    n.save(a.HERE/'producer-handoff.json',dict(schema='qualia.anatomy.producer-handoff/v1',wave=76,job=a.JOB,assetId=a.ASSET,
       producer=a.PRODUCER,candidateRun='canonical',packageRoot=a.HERE.as_posix(),scope=a.SCOPE,openScope=a.OPEN_SCOPE,
       candidateMember='outputs/'+a.SLUG+'.10d',hmc=a.pin(BUNDLE),nativeLeaf=a.pin(PB),strictHmc=a.pin(strict),selection=a.pin(selection),
       reopenMatch=True,sections=sections,targetReviews=target,planeReviews=planes,meshTriangleCount=tests['nativeLeaf']['meshTriangles'],
       transportLimit=limits,artifacts=[a.pin(p) for p in sorted(claims)],
       producerVisualReview='Reviewed three native bowel views and same-frame physical pathway projections.'))


if __name__=='__main__':
    {'bundle':bundle,'verify':verify,'handoff':handoff}[sys.argv[1]]()
