# Copyright (c) 2026 Timothy Charles Holborn
# CC BY-NC-ND 4.0 https://creativecommons.org/licenses/by-nc-nd/4.0/
"""Native bowel teaching tract with directly sourced same-chart selected cuffs."""
from collections import defaultdict, deque
import importlib.util
from itertools import product
import json
import math
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PRODUCTION=HERE.parent.parent
ATLAS=Path('C:/github/anatomy/working/medical-atlas')

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

prior=load('prior_geometric_audit',PRODUCTION/'anatomy-wave74/dig-liver-gallbladder-biliary-r2/author.py')
gold=prior.gold
native=prior.native
surface=prior.surface
native.HERE=HERE
NOTICE=native.NOTICE
JOB='DIG-INTESTINE'
PRODUCER='w76-p1-dig-full-bowel-tract'
ASSET='urn:qualia:anatomy:medical-atlas:digestive:adult-reference:adult-complete-duodenum-jejunum-ileum-ileocecal-appendix-ascending-transverse-descending-sigmoid-colon-and-anorectum-skl2:r3'
SLUG=ASSET.split(':')[-2]
CAVITIES={k:ASSET+'#'+v for k,v in {
   'small':'duodenojejunoileal-small-intestinal-lumen','large':'colonic-haustral-large-intestinal-lumen',
   'anorectal':'anorectal-ampullary-sphincteric-lumen'}.items()}
NEUTRAL=ASSET+'#unassigned-connected-intestinal-space'
WALL=ASSET+'#intestinal-tissue-wall'
PARTS=['duodenum-d1','duodenum-d2','duodenum-d3','duodenum-d4','duodenojejunal-flexure','jejunum','ileum',
       'ileocecal-valve','cecum','vermiform-appendix','ascending-colon','hepatic-flexure','transverse-colon','splenic-flexure',
       'descending-colon','sigmoid-colon','taenia-mesocolica','taenia-omentalis','taenia-libera','colonic-haustra',
       'rectosigmoid-junction','rectal-ampulla','rectal-transverse-fold-superior','rectal-transverse-fold-middle',
       'rectal-transverse-fold-inferior','anorectal-junction','anal-canal','internal-anal-sphincter','anal-verge']
SCOPE='Adult teaching-scale continuous small and large intestinal wall from the pyloric inlet to the anal verge. Includes four duodenal portions, mesenteric jejunoileal loops, a medial ileocecal ostium, blind cecal pole and vermiform appendix, haustrated colon, rectal ampulla with three asymmetric transverse folds and an anal outlet.'
OPEN_SCOPE='The modeled upper inlet and anal outlet are anatomically open. Small-bowel coils are compactly arranged for a teaching plate. Motility and sphincter fixtures demonstrate authored shape changes. Physiological transport, clinical validity, microstructure, perfusion and mesenteric attachment mechanics remain open.'
SOURCES={
 'regional-r2':ATLAS/'production-wave-75/evidence/packages/adult-ileocecal-valve-cecum-and-vermiform-appendix-junction-r2/adult-ileocecal-valve-cecum-and-vermiform-appendix-junction.10d',
}
REFERENCES={
 'Adult cadaveric and endoscopic ileocecal morphology':'https://pmc.ncbi.nlm.nih.gov/articles/PMC11230700/',
 'Clinical CT landmarks across four duodenal portions':'https://pmc.ncbi.nlm.nih.gov/articles/PMC4985211/',
 'CT and cadaveric mapping of mesenteric contiguity':'https://pubmed.ncbi.nlm.nih.gov/26186959/',
 'Rectosigmoid and rectal fold anatomical variation':'https://fileserver-az.core.ac.uk/download/524920130.pdf',
}
RUN=os.environ.get('W76_BOWEL_ATTEMPT','attempt-d')

def run_path():return HERE/RUN
def pin(p):return native.pin(p)
def canonical_source(scope):return run_path()/scope/'native'/(scope+'-archetype.10d')

def write_obj(path,points,faces):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        f.write(NOTICE+'\n')
        f.writelines('v '+' '.join(f'{v:.11f}' for v in p)+'\n' for p in points)
        f.writelines('f '+' '.join(str(v+1) for v in face)+'\n' for face in faces)

def convert(scope,obj):
    leaf=canonical_source(scope)
    if not leaf.exists():
        native.native(['convert-3d','--source',obj,'--out',leaf.parent,'--license','CC-BY-NC-ND-4.0',
            '--creator','Timothy Charles Holborn','--uri',ASSET+'#registered-'+scope,
            '--attribution',native.COPYRIGHT+' original continuous bowel authoring; '+native.LICENSE_URI],obj.with_suffix('.conversion.log'))
    return leaf

def screen(scope,leaf):
    stats=native.inspect_leaf(leaf)
    result=native.intersection_screen(native.decode_geometry(leaf))
    native.save(leaf.parent.parent/'physical-topology.json',dict(scope=scope,source=pin(leaf),native=stats,crossing=result))
    assert not any(stats[key] for key in ('boundaryEdges','nonmanifoldEdges','unbalancedEdges','degenerateFaces')),stats
    assert not result['properNonAdjacentCrossings'],(len(result['properNonAdjacentCrossings']),result['properNonAdjacentCrossings'][:18])
    print(scope,stats['meshTriangles'],len(stats['shells']),result['testedAabbOverlaps'],flush=True)
    return stats

def whole_mesh(scope='whole'):
    folder=run_path()/scope
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/(scope+'.obj')
    if not path.exists():
        cmd=['node',str(HERE/'shape.cjs'),str(path)]
        if scope=='actuated':cmd.append('actuated')
        r=subprocess.run(cmd,check=True,encoding='utf-8',capture_output=True)
        (folder/'shape.json').write_text(r.stdout,encoding='utf-8')
    leaf=convert(scope,path)
    screen(scope,leaf)
    return leaf

def rig_rows():
    plan=[(ASSET,65535)]
    roots=['duodenum-d1','cecum','rectal-ampulla']
    for j,name in enumerate(PARTS,1):
        if j<=7: root='duodenum-d1'
        elif j<=20: root='cecum'
        else: root='rectal-ampulla'
        inferred=PARTS.index(root)+1
        if name in roots or inferred>=j:inferred=0
        plan.append((ASSET+'#'+name,inferred))
    plan.extend((iri,PARTS.index(root)+1) for (key,iri),root in zip(CAVITIES.items(),roots))
    return plan

def joints():
    return '['+','.join(f'{{iri:"{iri}",'+(f'parent:{p},bone_length_m:0.01,' if p!=65535 else '')+
        'swing_twist_rad:[0,0,0,0],epistemic_tier:6,confidence_q8:155}' for iri,p in rig_rows())+']'

def field_folder(scope):return run_path()/scope/'native-field/export'
def section_source(scope):return field_folder(scope)/(scope+'-section-source.10d')

def bake(scope):
    folder=run_path()/scope/'native-field'
    path=canonical_source(scope)
    assert path.exists(),path
    r=[NOTICE.replace('# ','// '),'requires [capability("capability.invoke")];']
    rings=[[[-.004,0,-.004],[.004,0,-.004],[.004,0,.004],[-.004,0,.004]],
           [[-.004,.005,-.004],[.004,.005,-.004],[.004,.005,.004],[-.004,.005,.004]]]
    reader=ASSET+'#registered-reader'
    r.extend([native.loft('reader_bone',rings,caps=True,samples=2),
        native.invoke('reader_asset','manifold.compile_10d',f'{{mesh:reader_bone,entity_iri:"{ASSET}#reader-anchor"}}'),
        native.invoke('reader','kinetics.compile_skl2_rig',f'{{source:reader_asset,joints:[{{iri:"{reader}",swing_twist_rad:[0,0,0,0]}}]}}'),
        native.invoke('registered','kinetics.bind_skin_and_morphs',f'''{{source:"registered-input",rig:reader.rig,
           binds:[{{iri:"{reader}",world_position_m:[0,0,0],world_rotor_wxyz:[1,0,0,0]}}],actor_group_iri:"{reader}",
          context_iri:"{ASSET}",method:"envelope",falloff_m:0.5}}''')])
    lumen=CAVITIES.get(scope,NEUTRAL)
    res=56 if scope=='whole' else 48
    r.append(native.invoke('sealed','manifold.seal_sdf_brick_10d',f'''{{mesh:registered.mesh,entity_iri:"{ASSET if scope=='whole' else ASSET+'#registered-'+scope}",
           wall_iri:"{WALL}",lumen_iri:"{lumen}",resolution:{res},padding:0.003,narrow_band_voxels:4.0}}'''))
    outputs={f'{scope}-section-source.10d':'sealed.asset'}
    if scope=='whole':
        r.append(native.invoke('rigged','kinetics.compile_skl2_rig',f'{{source:sealed.asset,joints:{joints()}}}'))
        outputs[SLUG+'.10d']='rigged.container_10d'
    outputs[(SLUG if scope=='whole' else scope)+'.sdfb']='sealed.field'
    native.execute_vibe(folder,native.source(r,outputs),'native-field.hmc',[('registered-input','10d',path)])

if __name__=='__main__' and sys.argv[1]=='mesh':whole_mesh(sys.argv[2] if len(sys.argv)>2 else 'whole')
if __name__=='__main__' and sys.argv[1]=='field':bake(sys.argv[2])


def sin(angle):return math.sin(math.radians(angle))
def cos(angle):return math.cos(math.radians(angle))

PICKS={
 'large':dict(nominal='coronal-pan-intestinal-frame',reference=[0,0,1,0],
          name='coronal-pan-intestinal-frame-oblique-ascending-colon-72deg',
          plane=[0,sin(72),cos(72),.004*sin(72)-.002*cos(72)],center=[-.124,-.004,.002]),
 'small':dict(nominal='axial-duodenal-colonic-planes',reference=[0,1,0,-.047],
          name='axial-duodenal-colonic-planes',plane=[0,1,0,-.047],center=[-.067,.047,-.042]),
 'anorectal':dict(nominal='midsagittal-anorectal-ampulla',reference=[1,0,0,0],
          name='midsagittal-anorectal-ampulla-oblique-rectal-ampulla-76deg',
          plane=[cos(76),sin(76),0,.182*sin(76)],center=[0,-.182,-.030]),
}


def closed_profiles(scope):
    home=run_path()/scope
    home.mkdir(exist_ok=True,parents=True)
    src=canonical_source('whole')
    triangles=surface.mesh_surface(src)
    plane=PICKS[scope]['plane']
    normal=plane[:3]
    ref=PICKS[scope]['center']
    major=max(range(3),key=lambda i:abs(normal[i]))
    axes=[i for i in range(3) if i!=major]
    offsets=[-.009,-.006,-.003,0,.003,.006,.009]
    rings=[]
    profile_receipt=[]
    sides=120
    for offset in offsets:
        loc=[*normal,plane[3]-offset]
        record=surface.cut_contours(triangles,loc)
        assert not record['openVertices'],(scope,loc,record['openVertices'])
        contours=record['loops']
        internal=min((c for c in contours if c['nestingDepth']%2 and c['areaMm2']>10),key=lambda c:math.dist(c['centroidM'],ref))
        origin=tuple(internal['centroidM'][i] for i in axes)
        ext=min((c for c in contours if not c['nestingDepth']%2 and gold.polygon_inside(c['sectionCoordinates'],origin)),key=lambda r:r['areaMm2'])
        assert gold.polygon_inside(internal['sectionCoordinates'],origin)
        ring=[[],[]];thickness=[]
        for j in range(sides):
            angle=math.tau*(j+.157)/sides
            r=gold.radial(origin,internal['sectionCoordinates'],angle)
            rr=gold.radial(origin,ext['sectionCoordinates'],angle)
            assert rr-r>.0009,(scope,offset,j,rr-r)
            for k,radius in enumerate((r,rr)):
                p=[None,None,None]
                for axis,value in zip(axes,[origin[0]+radius*math.cos(angle),origin[1]+radius*math.sin(angle)]):p[axis]=value
                p[major]=-(loc[3]+sum(p[i]*normal[i] for i in axes))/normal[major]
                ring[k].append(p)
            thickness.append(rr-r)
        rings.append(ring)
        profile_receipt.append(dict(planeAbcd=loc,offsetM=offset,wholePhysicalLumen=internal,wholePhysicalWall=ext,
              minimumWallAlongProjectionM=min(thickness),maximumWallAlongProjectionM=max(thickness)))
    coords=[p for ring in rings for layer in ring for p in layer]
    faces=[]
    def connect(i,j,reverse=False):
        for k in range(sides):
            h=(k+1)%sides
            a,b=(i+k,i+h,j+h),(i+k,j+h,j+k)
            faces.extend([a[::-1],b[::-1]] if reverse else [a,b])
    for a,b in zip(range(len(rings)-1),range(1,len(rings))):
        q,r=a*2*sides,b*2*sides
        connect(q,r,True)
        connect(q+sides,r+sides)
    connect(0,sides)
    a=2*(len(rings)-1)*sides
    connect(a,a+sides,True)
    if sum(native.dot(coords[i],native.cross(coords[j],coords[k])) for i,j,k in faces)<0:
        faces=[f[::-1] for f in faces]
    obj=home/(scope+'.obj')
    if not obj.exists():write_obj(obj,coords,faces)
    leaf=convert(scope,obj)
    screen(scope,leaf)
    native.save(home/'registered-section-profile.json',dict(primary=pin(src),local=pin(leaf),planes=profile_receipt,scope=scope,
      notes='Seven source-derived radial profiles bound to actual metric primary wall and lumen. The two axial cuffs end open at the specimen crop. Local named picks require a closed 2D contour at the prescribed registered station.'))


def cuts():
    primary=section_source('whole')
    complete=primary.exists()
    output=run_path()/('native-sections' if complete else 'local-sections-trial')
    r=[NOTICE.replace('# ','// '),'requires [capability("capability.invoke")];']
    files={}
    plan=[(scope,item['name'],item['plane'],'sections') for scope,item in PICKS.items()]
    if complete:plan.extend(('whole',item['nominal'],item['reference'],'diagnostics') for item in PICKS.values())
    for i,(scope,name,plane,category) in enumerate(plan):
        var=f'cut_{i}'
        r.append(native.invoke(var,'manifold.configure_interactive_cutaway',f'{{source:"{scope}",plane_abcd:{json.dumps(plane)}}}'))
        files[f'{category}/{name}.json']=var+'.descriptor'
    scopes=list(PICKS)+(['whole'] if complete else [])
    native.execute_vibe(output,native.source(r,files),'sections.hmc',[(scope,'10d',section_source(scope)) for scope in scopes])
    for key in files:
        d=json.loads((output/'export'/key).read_bytes())
        print(key,d['cut_wall_triangles'],d['lumen_triangles'],flush=True)


def selected_sections(require_full=True):
    folder=run_path()/('native-sections' if require_full else 'local-sections-trial')/'export'
    primary=surface.mesh_surface(canonical_source('whole'))
    comparator=HERE/'supervisor/independent-cap-centroids.py'
    filtered=runpy.run_path(str(comparator))['exact_centroid_filter']
    matrix={}
    for scope,item in PICKS.items():
        name=item['name'];key='sections/'+name+'.json'
        p=folder/key; d=json.loads(p.read_bytes())
        selected=section_source(scope)
        assert d['source_sha256']==pin(selected)['sha256']
        counts=[g['index_count']//3 for g in d['pick_groups'] if g['surface_region']==2 and g['iri']==CAVITIES[scope]]
        assert d['cut_wall_triangles']>=200 and d['lumen_triangles']==sum(counts)>=350,(scope,d)
        field=field_folder(scope)/(scope+'.sdfb')
        raw_count,true_count=filtered(field,selected,d['plane_abcd'])
        assert raw_count==d['lumen_triangles'] and 350<=true_count<=raw_count,(scope,raw_count,true_count)
        local=surface.cut_contours(surface.mesh_surface(selected),d['plane_abcd'])
        true=[q for q in local['loops'] if q['nestingDepth']%2 and q['areaMm2']>5]
        assert len(true)==1 and not local['openVertices'],(scope,local['openVertices'],len(true))
        whole=surface.cut_contours(primary,d['plane_abcd'])
        alternatives=[q for q in whole['loops'] if q['nestingDepth']%2 and q['areaMm2']>5]
        compare=min(alternatives,key=lambda q:math.dist(q['centroidM'],true[0]['centroidM']))
        displacement=1000*math.dist(compare['centroidM'],true[0]['centroidM'])
        difference=abs(compare['areaMm2']-true[0]['areaMm2'])/compare['areaMm2']
        assert displacement<.25 and difference<.02,(scope,displacement,difference)
        neutral='diagnostics/'+item['nominal']+'.json'
        diagnostic=json.loads((folder/neutral).read_bytes()) if require_full else None
        if require_full:
            assert diagnostic['source_sha256']==pin(section_source('whole'))['sha256']
            assert diagnostic['cut_wall_triangles']>=200
            assert {g['iri'] for g in diagnostic['pick_groups'] if g['surface_region']==2}<={NEUTRAL}
        theta=math.degrees(math.acos(min(1,max(-1,sum(a*b for a,b in zip(item['reference'][:3],d['plane_abcd'][:3]))))))
        matrix[scope]=dict(targetIri=CAVITIES[scope],descriptor=pin(p),member='outputs/'+key,source=pin(selected),
          field=pin(field),planeAbcd=d['plane_abcd'],angleFromPrescribedDegrees=theta,
          selectedName=name,nativeWallTriangles=d['cut_wall_triangles'],genuineLumenTriangles=true_count,
          rawNativeLumenTriangles=raw_count,excludedBoundaryTriangles=raw_count-true_count,offTargetComponents=0,
          boundaryComparison='Renderer-matching positive tetrahedral caps. Count only triangle centroids contained in the one actual corresponding closed native inner-wall contour.',
          independentCentroidFilter=pin(comparator),
          actualWholeContour=compare,actualLocalContour=true[0],wholeOffTargetAreasMm2=[v['areaMm2'] for v in alternatives if v is not compare],
          relativeAreaDifference=difference,centroidDifferenceMm=displacement,mode='enclosed',
          nominalName=item['nominal'],nominalMember='outputs/'+neutral,nominalPlaneAbcd=item['reference'],
          nominalDescriptor=pin(folder/neutral) if diagnostic else None,
          nominalTissueTriangles=diagnostic['cut_wall_triangles'] if diagnostic else None,
          nominalRawUnassignedTriangles=diagnostic['lumen_triangles'] if diagnostic else None,
          boundaryScope='Enclosed transverse cross section of the continuous regional lumen. The complete tract and the registered coupon both remain open at their documented axial ends.')
    return matrix

if __name__=='__main__' and sys.argv[1]=='cuff':closed_profiles(sys.argv[2])
if __name__=='__main__' and sys.argv[1]=='cuts':cuts()
if __name__=='__main__' and sys.argv[1]=='select':
    print([(k,x['genuineLumenTriangles'],x['relativeAreaDifference']) for k,x in selected_sections('local' not in sys.argv).items()])


class SurfaceIntersections:
    def __init__(self,triangles,pitch=.009):
        self.triangles=triangles
        self.pitch=pitch
        self.bins=defaultdict(list)
        for i,t in enumerate(triangles):
            self.insert(i,t)

    def cells(self,points):
        bins=[]
        for axis in range(3):
            low=math.floor(min(p[axis] for p in points)/self.pitch-1e-8)
            high=math.floor(max(p[axis] for p in points)/self.pitch+1e-8)
            bins.append(range(low,high+1))
        return product(*bins)

    def insert(self,index,triangle):
        for p in self.cells(triangle):self.bins[p].append(index)

    def along(self,a,b):
        ray=native.sub(b,a)
        ids={i for p in self.cells([a,b]) for i in self.bins.get(p,())}
        fractions=[]
        for i in ids:
            A,B,C=self.triangles[i]
            u,v=native.sub(B,A),native.sub(C,A)
            h=native.cross(ray,v)
            d=native.dot(u,h)
            if abs(d)<1e-17:continue
            q=native.sub(a,A)
            s=native.dot(q,h)/d
            if not -1e-9<=s<=1+1e-9:continue
            w=native.cross(q,u)
            t=native.dot(ray,w)/d
            f=native.dot(v,w)/d
            if t>=-1e-9 and s+t<=1+1e-9 and 1e-7<f<1-1e-7:
                fractions.append(f)
        fractions.sort()
        return [v for i,v in enumerate(fractions) if not i or v-fractions[i-1]>1e-7]


def paths_from_shape():
    p=run_path()/'whole/shape.json'
    data=json.loads(p.read_bytes())['subjects']
    def mm(v):return tuple(x*.001 for x in v)
    small=data['ileum']; large=data['colon']; appendix=data['appendix']
    proximal=[(q['scope'],mm(q['p'])) for q in small['frames'][::-1]]
    colon=[(q['label'],mm(q['p'])) for q in large['frames']]
    valve=[('ileocecal-valve',mm(small[k])) for k in ('portExteriorMm','portCenterMm','portLumenMm')]
    valve.append(('cecum',(-.121,mm(small['portCenterMm'])[1],.004)))
    start_colon=min(range(len(colon)),key=lambda i:math.dist(colon[i][1],valve[-1][1]))
    cecum_route=[('cecal-floor',q) for _,q in colon[3:start_colon+1]][::-1]
    appendix_root=[('cecum',(-.121,mm(appendix['portCenterMm'])[1],.004)),
         ('appendiceal-ostium',mm(appendix['portLumenMm'])),('appendiceal-ostium',mm(appendix['portCenterMm'])),
         ('appendiceal-ostium',mm(appendix['portExteriorMm']))]
    appendicular=appendix_root+[(q['scope'],mm(q['p'])) for q in appendix['frames'][:-2]]
    return proximal+valve+colon[start_colon+1:],appendicular,cecum_route


def physical_routes():
    leaf=canonical_source('whole')
    tri=surface.mesh_surface(leaf)
    mesh=SurfaceIntersections(tri)
    main,appendix,cecum=paths_from_shape()
    proof={}
    for name,track in [('continuous-bowel',main),('appendix',appendix),('cecal-pole',cecum)]:
        checks=[]
        for (one,a),(two,b) in zip(track,track[1:]):
            hit=mesh.along(a,b)
            assert not hit,(name,one,two,a,b,hit)
            checks.append(dict(fromRegion=one,toRegion=two,fromM=a,toM=b,wallCrossings=hit))
        proof[name]=dict(lengthM=sum(math.dist(a,b) for (_,a),(_,b) in zip(track,track[1:])),
           junctions=[x for x in checks if x['fromRegion']!=x['toRegion']],segments=checks)

    def extension(label,first,second,distance,expected):
        vector=native.sub(second,first)
        v=math.dist(first,second)
        assert v>0
        last=tuple(c+distance*t/v for c,t in zip(second,vector))
        hits=mesh.along(first,last)
        assert len(hits)==expected,(label,first,last,hits)
        return dict(fromM=first,throughM=second,probeOutsideM=last,exactMeshWallCrossingFractions=hits)
    ports={'openPyloricInlet':extension('pyloric',main[1][1],main[0][1],.024,0),
           'openAnalVerge':extension('anus',main[-2][1],main[-1][1],.024,0),
           'blindAppendicealTip':extension('appendix',appendix[-2][1],appendix[-1][1],.018,2),
           'blindCecalPole':extension('cecum',cecum[-2][1],cecum[-1][1],.024,2)}
    i0=next(i for i,(label,_) in enumerate(main) if label=='ileocecal-valve')
    def path_length(track):return sum(math.dist(a,b) for (_,a),(_,b) in zip(track,track[1:]))
    lengths=dict(smallIntestinePyloricTrimToIleocecalOstiumM=path_length(main[:i0+2]),
       cecalOstiumToAnalVergeThroughColonAndRectumM=path_length(main[i0+1:]),
       entirePyloricToAnalMainPathM=path_length(main),
       appendicealOstiumToBeforeBlindTipM=path_length(appendix[2:]),
       cecalSidePathToBeforeBlindPoleM=path_length(cecum))
    assert abs(lengths['smallIntestinePyloricTrimToIleocecalOstiumM']+lengths['cecalOstiumToAnalVergeThroughColonAndRectumM']-
               lengths['entirePyloricToAnalMainPathM'])<1e-12
    extra={}
    whole=surface.mesh_surface(leaf)
    for scope,item in PICKS.items():
        exact=surface.cut_contours(whole,item['reference'])
        actual=surface.cut_contours(whole,item['plane'])
        extra[scope]=dict(nominalPlane=item['reference'],nominalPhysicalContours=exact,selectedPlane=item['plane'],selectedPhysicalContours=actual)
    native.save(run_path()/'whole/physical-continuity.json',dict(source=pin(leaf),paths=proof,openAndBlindControls=ports,wholeSections=extra,
        articulatedChartLengthM=lengths,coordinateConvention='Metres. Positive X is subject left, positive Y superior, positive Z anterior. No donor-specific placement.',
        lengthApplicability='Distances follow the authored lumen centerline in this compact adult teaching chart. Mesenteric loops are deliberately shortened and arranged in two depth bands. The four-part duodenum and each downstream junction are included. The pyloric inlet trims the absent stomach connection, and the open anal verge terminates the modeled distal end. The measured lengths carry no population-normal or patient-specific inference.',
        shape='Single oriented bowel tissue barrier. The full lumen runs through a true ileocecal aperture and has two genuine external termini. The cecal pole and appendix are blind branches.'))
    print('physical routes',[(k,v['lengthM'],len(v['segments'])) for k,v in proof.items()],lengths,flush=True)


if __name__=='__main__' and sys.argv[1]=='physical':physical_routes()


def signed_grid(diagnostic):
    if not diagnostic:
        field=field_folder('whole')/(SLUG+'.sdfb')
        leaf=field_folder('whole')/(SLUG+'.10d')
        return gold.RegisteredGrid(field,leaf),field,leaf
    leaf=canonical_source('whole')
    p=run_path()/'whole/independent-56-sample.sdf'
    if not p.exists():
        points,tris=native.decode_geometry(leaf)
        inp=p.with_suffix('.coordinates.json');inp.write_text(json.dumps(dict(points=points,faces=tris),separators=(',',':')),encoding='utf-8')
        strategy=PRODUCTION/'anatomy-wave73/ax-cervical-c1-c7-column-r2/sample-field.cjs'
        result=subprocess.run(['node',str(strategy),str(inp),str(p)],check=True,encoding='utf-8',capture_output=True)
        p.with_suffix('.sampling.log').write_text(result.stdout,encoding='utf-8')
    raw=p.read_bytes();signature,n,*geometry=struct.unpack_from('<8sI6f',raw)
    assert signature==b'Q42SDF16' and n==56
    def distance(idx):
        x,y,z=idx
        return struct.unpack_from('<f',raw,36+4*(x+n*(y+n*z)))[0]
    restore=surface.field_lattice
    try:
        surface.field_lattice=lambda _: (geometry[:3],geometry[3:],[n]*3,None,distance)
        grid=gold.RegisteredGrid(p,leaf)
    finally:surface.field_lattice=restore
    return grid,p,leaf


def line_distance(point,A,B):
    v=native.sub(B,A)
    if native.dot(v,v)<1e-20:return math.dist(point,A)
    d=native.sub(point,A)
    t=min(1,max(0,native.dot(v,d)/native.dot(v,v)))
    return math.dist(point,tuple(x+t*d for x,d in zip(A,v)))


def signed_routes(diagnostic=False):
    model,field,primary=signed_grid(diagnostic)
    mesh=SurfaceIntersections(model.triangles)
    main,appendix,cecum=paths_from_shape()
    skip=[]

    def seed(point):
        closest=model.cell(point)
        choices=[]
        for q in product(*(range(x-1,x+2) for x in closest)):
            if model.inside(q) and model.distance(q)>0:
                r=model.world(q)
                choices.append((math.dist(point,r),q,r))
        item=next((q for delta,q,r in sorted(choices) if delta<=.0095 and not mesh.along(point,r)),None)
        return item

    def challenge(name,track):
        junc={i for i,pair in enumerate(zip(track,track[1:])) if pair[0][0]!=pair[1][0]}
        steps=sorted(set(range(0,len(track),4))|{len(track)-1}|junc|{i+1 for i in junc})
        gates={i:seed(track[i][1]) for i in steps}
        evidence=[]
        for i,j in zip(steps,steps[1:]):
            a,b=gates[i],gates[j]
            lname,rname=track[i][0],track[j][0]
            if a is None or b is None:
                skip.append(dict(path=name,fromStation=i,toStation=j,fromRegion=lname,toRegion=rname,reason='No physically registered raw positive node near one anchor.'))
                continue
            spine=[p for _,p in track[i:j+1]]
            segments=list(zip(spine,spine[1:]))
            route=None
            for width in (.010,.014,.018):
                try:
                    route=model.tracer(a,b,lambda p:min(line_distance(p,r,s) for r,s in segments)<width)
                    break
                except ValueError:pass
            if route:
                evidence.append(dict(fromStation=i,toStation=j,fromRegion=lname,toRegion=rname,corridorRadiusM=width,**route))
            else:
                skip.append(dict(path=name,fromStation=i,toStation=j,fromRegion=lname,toRegion=rname,
                     fromNativePointM=model.world(a),toNativePointM=model.world(b),reason='No physical positive 14-edge chain within 18 mm of the exact lumen route.'))
        return dict(sampledSegments=evidence,checkedJunctions=[r for r in evidence if r['fromRegion']!=r['toRegion']])

    paths={name:challenge(name,t) for name,t in [('continuous-bowel',main),('appendix',appendix),('cecal-pole',cecum)]}
    ports={}
    for label,(inner,tip) in [('pyloric',(main[4][1],main[0][1])),('anal-verge',(main[-5][1],main[-1][1]))]:
        u=native.sub(tip,inner);length=math.dist(inner,tip)
        outside=tuple(x+.018*i/length for x,i in zip(tip,u))
        root=seed(inner)
        assert root is not None,(label,inner)
        candidates=[]
        for q in product(*(range(max(0,j-2),min(n,j+3)) for j,n in zip(model.cell(outside),model.size))):
            p=model.world(q)
            longitudinal=native.dot(native.sub(p,tip),u)/length
            if .003<longitudinal and line_distance(p,tip,outside)<.011 and model.distance(q)>0 and not mesh.along(tip,p):
                candidates.append((math.dist(p,outside),q))
        assert candidates,(label,tip,outside)
        dst=min(candidates)[1]
        route=model.tracer(root,dst,lambda p:line_distance(p,inner,outside)<.014)
        outside_point=model.world(dst)
        ports[label]=dict(inTargetAnchorM=model.world(root),nativeExteriorPointM=outside_point,cutBoundaryM=tip,
             trueAnatomicalPort=True,linearMeshCrossings=mesh.along(tip,outside_point),route=route)
    output='independent-56-signed-diagnostic.json' if diagnostic else 'signed-14-edge-continuity.json'
    native.save(run_path()/'whole'/output,dict(source=pin(primary),field=pin(field),size=model.size,originM=model.origin,
         spacingM=model.pitch,neighborCount=14,paths=paths,unresolvedSampledIntervals=skip,openTermini=ports,
         scope='Directed signed path checks use exact native segment intersection to prevent cutting across thin walls or neighboring folds. Anatomically native exterior is reached through the named terminal openings. Clean centerline and closed appendiceal tip proofs are retained separately.'))
    print('signed paths',[(n,len(p['sampledSegments']),len(p['checkedJunctions'])) for n,p in paths.items()],len(skip),flush=True)


if __name__=='__main__' and sys.argv[1]=='signed':signed_routes('diagnostic' in sys.argv[2:])


def binary_sections(path):
    data=path.read_bytes()
    at,count=struct.unpack_from('<II',data,56)
    result={}
    for i in range(count):
        row=at+i*24
        start,size=struct.unpack_from('<II',data,row+4)
        result[data[row]]=data[start:start+size]
    return result


def motion_fixture():
    study=json.loads((run_path()/'whole/shape.json').read_bytes())['subjects']
    root=run_path()/'motion'
    root.mkdir(exist_ok=True)
    base=canonical_source('whole')
    moved=canonical_source('actuated')
    coords,faces=native.decode_geometry(base)
    alternate,af=native.decode_geometry(moved)
    assert faces==af
    def original(scope):
        p=run_path()/scope/(scope+'.obj')
        return [tuple(map(float,s.split()[1:])) for s in p.read_text(encoding='utf-8').splitlines() if s.startswith('v ')]
    source=original('whole'); changed=original('actuated')
    assert len(source)==len(changed)==len(coords)
    controls={'ileal-peristaltic-constriction':{},'anal-sphincter-contraction':{}}
    for i,(a,b) in enumerate(zip(source,changed)):
        delta=native.sub(b,a)
        if math.dist(a,b)<2e-6:continue
        key='anal-sphincter-contraction' if a[1]<-.219 else 'ileal-peristaltic-constriction'
        controls[key][i]=delta
    assert all(len(nodes)>20 for nodes in controls.values())
    landmark={}
    for group in study.values():
        for item in group['frames']:
            key=item.get('scope',item.get('label')).lower()
            landmark[key]=[x*.001 for x in item['p']]
    landmark.update({'cecum':[-.121,-.076,.004],'ileocecal-valve':[x*.001 for x in study['ileum']['portCenterMm']],
        'vermiform-appendix':[-.087,-.119,-.035],'rectal-ampulla':[0,-.183,-.031],'internal-anal-sphincter':[0,-.240,-.009]})
    landmark.update({k.rsplit('#',1)[-1]:landmark[scope] for k,scope in zip(CAVITIES.values(),['jejunum','descending','rectal-ampulla'])})
    fields=[]
    for key,vertices in controls.items():
        deltas=','.join(f'{{vertex:{i},position_m:{json.dumps([round(v,9) for v in x])}}}' for i,x in vertices.items())
        fields.append(f'{{iri:"{ASSET}#{key}",deltas:[{deltas}]}}')
    r=[NOTICE.replace('# ','// '),'requires [capability("capability.invoke")];']
    limits=[[[-.003,0,-.003],[.003,0,-.003],[.003,0,.003],[-.003,0,.003]],
            [[-.003,.005,-.003],[.003,.005,-.003],[.003,.005,.003],[-.003,.005,.003]]]
    r.extend([native.loft('stage_anchor',limits,caps=True,samples=2),
        native.invoke('anchor','manifold.compile_10d',f'{{mesh:stage_anchor,entity_iri:"{ASSET}#contractile-rig-anchor"}}'),
        native.invoke('rig','kinetics.compile_skl2_rig',f'{{source:anchor,joints:{joints()}}}')])
    binds=','.join(f'{{iri:"{iri}",world_position_m:{json.dumps(landmark.get(iri.rsplit("#",1)[-1],[0,0,0]))},world_rotor_wxyz:[1,0,0,0]}}' for iri,_ in rig_rows())
    r.append(native.invoke('moving','kinetics.bind_skin_and_morphs',f'''{{source:"native-rest",rig:rig.rig,binds:[{binds}],
        actor_group_iri:"{ASSET}",context_iri:"{ASSET}",method:"envelope",falloff_m:0.45,morph_targets:[{','.join(fields)}]}}'''))
    native.execute_vibe(root,native.source(r,{'full-bowel-contraction-rig.10d':'moving.container_10d'}),'bowel-motion.hmc',
        [('native-rest','10d',base)])
    leaf=root/'export/full-bowel-contraction-rig.10d'
    rest,indices=native.decode_geometry(leaf)
    assert rest==coords and indices==faces
    payload=binary_sections(leaf)
    mid=payload[15]
    info=[t for t in range(112,len(mid),48) if struct.unpack_from('<H',mid,t+8)[0]==0x201]
    assert len(info)==1,info
    at=info[0]
    sec=struct.unpack_from('<I',mid,at+20)[0]
    start,length=struct.unpack_from('<QQ',mid,at+28)
    morph=payload[sec][start:start+length]
    magic,version,num,verts,flags,scale=struct.unpack_from('<4sHHIIf',morph)
    assert (magic,version,num,verts)==(b'MRP1',1,2,len(coords)) and flags&1
    assert payload[16][:4]==b'SKL1'
    replay=[list(p) for p in rest];current=[set(),set()]
    for dx,dy,dz,nx,ny,nz,slot,tx,ty,v in struct.iter_unpack('<3h3bB2bI',morph[32:]):
        assert v not in current[slot] and v in tuple(controls.values())[slot]
        current[slot].add(v)
        for j,d in enumerate((dx,dy,dz)):replay[v][j]+=d*scale/32767
    assert [len(v) for v in current]==[len(v) for v in controls.values()]
    assert not current[0]&current[1]
    stationary=sum(i not in current[0]|current[1] and tuple(q)==a for i,(a,q) in enumerate(zip(rest,replay)))
    assert stationary==len(coords)-sum(map(len,current))
    frames=study['ileum']['frames']
    at=min(range(len(frames)),key=lambda i:abs(frames[i]['arc']-580))
    p=[x*.001 for x in frames[at]['p']]
    tail=native.sub(frames[at+1]['p'],frames[at-1]['p']);l=math.sqrt(native.dot(tail,tail));tail=[x/l for x in tail]
    cases={}
    for name,plane,center in [('ileal-contraction',[*tail,-native.dot(tail,p)],p),('anal-contraction',[0,1,0,.240],[0,-.240,-.010])]:
        areas=[]
        for points in (rest,replay):
            report=surface.cut_contours([tuple(points[j] for j in t) for t in faces],plane)
            row=min((q for q in report['loops'] if q['nestingDepth']%2 and q['areaMm2']>3),key=lambda q:math.dist(q['centroidM'],center))
            areas.append(row['areaMm2'])
        assert areas[1]<areas[0]*.9,(name,areas)
        cases[name]=dict(planeAbcd=plane,restAreaMm2=areas[0],activatedAreaMm2=areas[1],contractionFraction=1-areas[1]/areas[0])
    residual=max(math.dist(p,q) for p,q in zip(replay,alternate))
    assert residual<.000014,residual
    intersections=native.intersection_screen((replay,faces))
    assert not intersections['properNonAdjacentCrossings'],intersections
    native.save(root/'motion-replay.json',dict(native=pin(leaf),rebuiltActuated=pin(moved),boundRest=pin(base),nativeSlots={k:len(v) for k,v in controls.items()},
         motion=cases,stationaryVertices=stationary,maximumNativeVsIndependentPoseResidualM=residual,properWallCrossings=intersections['properNonAdjacentCrossings'],
         scope='Unit activation of two stored signed native MRP1 channels on the SKL1 skin carrier compiled from the same exact SKL2 navigation joint addresses. The primary separately retains the full SKL2 rig. The shape fixture retains an open channel. Physiological pressure, wall constitutive response and muscle activation are unmodeled.'))


if __name__=='__main__' and sys.argv[1]=='motion':motion_fixture()


def appendix_crop():
    p=canonical_source('whole')
    points,faces=native.decode_geometry(p)
    shape=json.loads((run_path()/'whole/shape.json').read_bytes())['subjects']
    indices={x for row in shape.values() for kind in ('innerRings','outerRings') for ring in row[kind] for x in ring if x is not None}
    ap=shape['appendix']
    start=1
    inner,outer=ap['innerRings'][start:],ap['outerRings'][start:]
    keep=set(x for matrix in (inner,outer) for ring in matrix for x in ring)
    for f in faces:
        if sum(v in keep for v in f)==2:
            keep.update(v for v in f if v not in indices)
    incoming=[f for f in faces if all(v in keep for v in f)]
    use={v for f in incoming for v in f}
    assert use==keep and len(use)>200
    directed={(f[i],f[(i+1)%3]) for f in incoming for i in range(3)}
    ring=outer[0]
    reversed_winding=(ring[0],ring[1]) in directed
    for i in range(len(ring)):
        j=(i+1)%len(ring)
        A=[outer[0][i],outer[0][j],inner[0][j]]
        B=[outer[0][i],inner[0][j],inner[0][i]]
        incoming.extend([A[::-1],B[::-1]] if reversed_winding else [A,B])
    ids={k:i for i,k in enumerate(sorted(keep))}
    dst=run_path()/'appendix'
    dst.mkdir(exist_ok=True)
    obj=dst/'appendix.obj'
    if not obj.exists():write_obj(obj,[points[i] for i in ids],[tuple(ids[v] for v in f) for f in incoming])
    out=convert('appendix',obj)
    screen('appendix',out)
    rebuilt,m=native.decode_geometry(out)
    assert max(math.dist(a,b) for a,b in zip(rebuilt,[points[i] for i in ids]))<6e-6
    native.save(dst/'crop-registration.json',dict(primary=pin(p),cropped=pin(out),innerStartsAtOriginalRing=start,
         knownInletM=[v*.001 for v in ap['frames'][start]['p']],
         scope='Exact metric wall submesh of the distal appendix with a new cut rim only at the open regional inlet. The anatomical blind end is retained from the full tract.'))


def appendix_signed():
    src=section_source('appendix')
    field=field_folder('appendix')/'appendix.sdfb'
    grid=gold.RegisteredGrid(field,src)
    exact=SurfaceIntersections(grid.triangles)
    m=json.loads((run_path()/'whole/shape.json').read_bytes())['subjects']['appendix']
    frames=[tuple(.001*v for v in q['p']) for q in m['frames'][2:-2]]
    seeds=[]
    for r in frames:
        i=grid.cell(r)
        options=[]
        for j in product(*(range(x-1,x+2) for x in i)):
            if not grid.inside(j) or grid.distance(j)<=0:continue
            p=grid.world(j)
            if not exact.along(r,p):options.append((math.dist(r,p),j))
        assert options,r
        seeds.append(min(options)[1])
    routes=[]
    for a,b,p,q in zip(seeds,seeds[1:],frames,frames[1:]):
        r=grid.tracer(a,b,lambda v:line_distance(v,p,q)<.005)
        routes.append(r)
    hp=run_path()/'whole/appendix-registered-signed.json'
    native.save(hp,dict(source=pin(src),field=pin(field),registration=pin(run_path()/'appendix/crop-registration.json'),
        grid=grid.size,neighborCount=14,bodyRoutes=routes,terminalPhysicalProof=pin(run_path()/'whole/physical-continuity.json'),
        minimumSignedM=min(r['minimumSignedM'] for r in routes),scope='Ordered, mesh-clear positive 14-edge path from near the registered appendiceal ostium overlap to the distal blind-tip challenge. The signed field is a finite same-frame regional crop, with the full primary exterior and cecal communication measured separately.'))
    print('appendix regional',len(routes),flush=True)


if __name__=='__main__' and sys.argv[1]=='appendix':appendix_crop()
if __name__=='__main__' and sys.argv[1]=='appendix-signed':appendix_signed()


def landmarks():
    leaf=canonical_source('whole')
    pts,faces=native.decode_geometry(leaf)
    whole=[tuple(pts[j] for j in f) for f in faces]
    shape=json.loads((run_path()/'whole/shape.json').read_bytes())['subjects']
    small=shape['ileum'];colon=shape['colon'];ap=shape['appendix']

    def pose(frame):return tuple(x*.001 for x in frame['p'])

    def section(geometry,i):
        frames=geometry['frames']; p=pose(frames[i]);  A=pose(frames[max(0,i-1)]); B=pose(frames[min(len(frames)-1,i+1)])
        vec=native.sub(B,A); tangent=[v/math.dist(A,B) for v in vec]
        plane=[*tangent,-native.dot(tangent,p)]
        actual=surface.cut_contours(whole,plane)
        q=min((l for l in actual['loops'] if l['nestingDepth']%2 and l['areaMm2']>6),key=lambda l:math.dist(l['centroidM'],p))
        assert math.dist(q['centroidM'],p)<.01
        return dict(centerM=p,planeAbcd=plane,areaMm2=q['areaMm2'],contourCentroidM=q['centroidM'])

    parts={}
    for geom,key,labels in [(small,'scope',['duodenum-D1','duodenum-D2','duodenum-D3','duodenum-D4','duodenojejunal-flexure','jejunum','ileum','terminal-ileum']),
         (colon,'label',['ascending','hepatic-flexure','transverse','splenic-flexure','descending','sigmoid','rectosigmoid','rectal-ampulla','anal-canal'])]:
        for label in labels:
            region=[i for i,x in enumerate(geom['frames']) if x[key]==label]
            assert region,label
            start,end=pose(geom['frames'][region[0]]),pose(geom['frames'][region[-1]])
            parts[label]=dict(physicalSection=section(geom,region[len(region)//2]),firstStoredStationM=start,lastStoredStationM=end,
              chartLengthWithinLabelM=sum(math.dist(pose(geom['frames'][i]),pose(geom['frames'][i+1])) for i in region[:-1]))

    valve=[]
    for i in [1,2,3,5]:
        row=section(small,i)
        loop=small['innerRings'][i]; profile=[pts[v] for v in loop]
        centroid=tuple(sum(p[k] for p in profile)/len(profile) for k in range(3))
        radii=[math.dist(q,centroid) for q in profile]
        row.update(authoredArcMm=small['frames'][i]['arc'],innerRadialMinMaxMm=[1000*min(radii),1000*max(radii)])
        valve.append(row)
    assert min(q['areaMm2'] for q in valve)>10
    assert min(q['innerRadialMinMaxMm'][0] for q in valve[:2])<min(q['innerRadialMinMaxMm'][0] for q in valve[2:])

    muscular_relief=[]
    for region in ('ascending','transverse','descending'):
        ii=[i for i,x in enumerate(colon['frames']) if x['label']==region]
        data=[]
        for i in ii[2:-2]:
            row=colon['outerRings'][i]
            radii=[1000*math.dist(pose(colon['frames'][i]),pts[v]) for v in row]
            relief=[radii[j]-(radii[(j+2)%len(row)]+radii[(j-2)%len(row)])/2 for j in (1,11,22)]
            data.append(dict(stationM=pose(colon['frames'][i]),nominalTubeRadiusMm=colon['frames'][i]['r'],
               measuredMeanRadiusMm=sum(radii)/len(radii),threeTaeniaLocalReliefMm=relief))
        assert data,region
        adjusted=[p['measuredMeanRadiusMm']-p['nominalTubeRadiusMm'] for p in data]
        assert max(adjusted)-min(adjusted)>1.0,(region,adjusted)
        muscular_relief.append(dict(colonRegion=region,haustraPeakToTroughMm=max(adjusted)-min(adjusted),
            taeniaPerBandMedianMm=[sorted(p['threeTaeniaLocalReliefMm'][i] for p in data)[len(data)//2] for i in range(3)],samples=data))

    folds=[]
    for y in (-.165,-.179,-.196):
        k=min(range(len(colon['frames'])),key=lambda i:abs(pose(colon['frames'][i])[1]-y))
        pairs=list(zip(colon['innerRings'][k],colon['outerRings'][k]))
        width=[1000*math.dist(pts[i],pts[j]) for i,j in pairs]
        peak=max(range(len(width)),key=width.__getitem__)
        assert max(width)-min(width)>2.0,(y,width)
        folds.append(dict(stationM=pose(colon['frames'][k]),innerFoldTipM=pts[pairs[peak][0]],
             wallAndFoldProjectedWidthMm=width[peak],minimumUnfoldedWallWidthMm=min(width)))
    native.save(run_path()/'whole/landmark-motion-measurements.json',dict(primary=pin(leaf),parts=parts,ileocecalSlitAndLips=valve,
        appendixNativeSection=section(ap,len(ap['frames'])//2),haustraAndTaeniae=muscular_relief,houstonFolds=folds,
        anatomicalScope='The counts and dimensions describe the authored teaching specimen. A compact mesenteric layout and one particular ileocecal and rectal variation are demonstrated.'))


if __name__=='__main__' and sys.argv[1]=='landmarks':landmarks()


def alias_pressure(diagnostic=False):
    grid,path,leaf=signed_grid(diagnostic)
    exact=SurfaceIntersections(grid.triangles)
    main,app,cecum=paths_from_shape()
    last=[(main[0][1],main[4][1],.023),(main[-1][1],main[-5][1],.014)]
    gates=[]
    for tip,inside,r in last:
        v=native.sub(tip,inside);l=math.dist(tip,inside)
        gates.append((tip,tuple(d/l for d in v),r))

    def leave_open_cell(point):
        for tip,v,r in gates:
            offset=native.sub(point,tip)
            proj=native.dot(offset,v)
            if proj>-.0013 and native.dot(offset,offset)-proj*proj<r*r:return False
        return True

    probes={}
    for scope in ('duodenum-D2','jejunum','ileum','cecum','ascending','transverse','descending','sigmoid','rectal-ampulla','anal-canal'):
        q=[p for code,p in main if code==scope];point=q[len(q)//2]
        node=grid.cell(point)
        seek=[]
        for l in product(*(range(j-1,j+2) for j in node)):
            if grid.inside(l) and grid.distance(l)>0 and not exact.along(point,grid.world(l)):
                seek.append((math.dist(point,grid.world(l)),l))
        assert seek,scope
        probes[scope]=min(seek)[1]

    def flood(use_exact):
        start=probes['duodenum-D2']; queue=deque([start]);seen={start:None};edge_probes=[];outside=None
        while queue:
            p=queue.popleft()
            if any(i in (0,n-1) for i,n in zip(p,grid.size)) and outside is None:outside=p
            for change in grid.edges:
                q=tuple(x+d for x,d in zip(p,change))
                if q in seen or not grid.inside(q) or not leave_open_cell(grid.world(q)) or grid.distance(q)<=0:continue
                if use_exact and not grid.clear_edge(p,q):
                    edge_probes.append((p,q));continue
                seen[q]=p;queue.append(q)
        return seen,outside,edge_probes
    route,outside,rejected=flood(True)
    raw,raw_exit,_=flood(False)
    assert outside is None and all(q in route for q in probes.values()),(outside,[k for k,v in probes.items() if v not in route])
    buckets={}
    for a,b in set(rejected):
        if b in route:continue
        p,q=grid.world(a),grid.world(b)
        bin=tuple(round((u+v)*50) for u,v in zip(p,q))
        if bin not in buckets:
            faces=exact.along(p,q)
            assert faces,(p,q)
            buckets[bin]=dict(midpointBucket10mm=bin,count=0,exampleSegmentM=[p,q],physicalBoundaryIntersections=faces,
                 wallChordM=(faces[-1]-faces[0])*math.dist(p,q) if len(faces)>1 else None)
        buckets[bin]['count']+=1
    witness=[]
    node=raw_exit
    while node is not None:
        witness.append(node);node=raw[node]
    witness.reverse()
    node_pairs=[]
    for a,b in zip(witness,witness[1:]):
        if not grid.clear_edge(a,b):node_pairs.append(dict(edgeM=[grid.world(a),grid.world(b)],physicalCrossingFractions=exact.along(grid.world(a),grid.world(b))))
    assert not raw_exit or node_pairs
    dst='independent-field-alias-diagnostic.json' if diagnostic else 'native-field-alias-diagnostic.json'
    native.save(run_path()/'whole'/dst,dict(primary=pin(leaf),field=pin(path),
        blockedNaturalTermini=[dict(tipM=p,normal=v,maskRadiusM=r) for p,v,r in gates],neighborhood=14,
        tenInteriorLandmarkProbes={k:grid.world(v) for k,v in probes.items()},rawExteriorReach=bool(raw_exit),
        rawReachNodeCount=len(raw),wallVettedExteriorReach=False,wallVettedReachNodeCount=len(route),
        nativeRawAliasClusters=list(buckets.values()),frontierAliasCount=sum(b['count'] for b in buckets.values()),
        rawShortestExteriorWitnessM=[grid.world(q) for q in witness],physicallyInvalidRawSteps=node_pairs,
        implication='Both genuine terminal aperture routes were independently documented before masking. Vetoing exact native wall-crossing segments leaves the named main bowel regions connected and prevents exterior shortcut. Raw positive whole-grid connectivity is conditionally interpreted at thin bowel walls and close appositions.'))
    print('aperture-masked raw / physical exterior',bool(raw_exit),False,len(buckets),sum(b['count'] for b in buckets.values()),flush=True)


if __name__=='__main__' and sys.argv[1]=='aliases':alias_pressure('diagnostic' in sys.argv[2:])


def regional_signed():
    evidence={}
    for scope,item in PICKS.items():
        geometry=section_source(scope)
        field=field_folder(scope)/(scope+'.sdfb')
        grid=gold.RegisteredGrid(field,geometry)
        receipt=run_path()/scope/'registered-section-profile.json'
        data=json.loads(receipt.read_bytes())['planes']
        norm=data[3]['planeAbcd'][:3]
        centres=[x['wholePhysicalLumen']['centroidM'] for x in data]
        seeds=[grid.cell(x) for x in centres]
        values=[grid.distance(q) for q in seeds]
        assert min(values)>0,(scope,values)
        center=grid.world(seeds[3])
        axial=lambda q:native.dot(norm,native.sub(q,center))
        radial=lambda q:math.sqrt(max(0.,math.dist(q,center)**2-axial(q)**2))
        radius=.006 if scope=='small' else .011
        ends=[]
        for sign,end in [(-1,seeds[0]),(1,seeds[-1])]:
            route=grid.tracer(seeds[3],end,lambda q:radial(q)<radius and sign*axial(q)>-.002)
            beyond=grid.tracer(end,None,lambda q:radial(q)<radius and sign*axial(q)>.006,boundary=True)
            ends.append(dict(direction=sign,withinClosedPlanarLumenAlongOpenCoupon=route,throughCropToExterior=beyond))
        evidence[scope]=dict(source=pin(geometry),field=pin(field),sourceExactProfile=pin(receipt),
             lumenIri=CAVITIES[scope],anchorSignedM=values,openCuffEnds=ends)
    native.save(run_path()/'whole/regional-signed-14-edge.json',dict(regions=evidence,neighborCount=14,
        scope='Registered regional wall cuffs provide closed native transverse pick contours. Positive, surface-vetted 14-edge routes from their midplanes reach the two intentionally open crop ends.'))


if __name__=='__main__' and sys.argv[1]=='regional':regional_signed()
